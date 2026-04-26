// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {IAccessControl} from "@openzeppelin/contracts/access/IAccessControl.sol";
import {StrategyVault} from "../src/StrategyVault.sol";
import {MockUSDC} from "./mocks/MockUSDC.sol";
import {MockTradeTarget} from "./mocks/MockTradeTarget.sol";

contract StrategyVaultTest is Test {
    StrategyVault internal vault;
    MockUSDC internal usdc;
    MockTradeTarget internal tradeTarget;

    address internal admin = address(0xA11CE);
    address internal trader = address(0xB07);
    address internal creator = address(0xC0DE);
    address internal platform = address(0xFEE);
    address internal alice = address(0xA1);
    address internal bob = address(0xB0B);

    uint256 internal constant ONE_USDC = 1e6;
    uint256 internal constant AUM_CAP = 1_000_000 * ONE_USDC;
    uint256 internal constant MAX_DD_BPS = 2_000;          // 20%
    uint256 internal constant CREATOR_FEE_BPS = 1_500;     // 15% of profits → creator
    uint256 internal constant PLATFORM_CUT_BPS = 500;      // 5% of profits → platform

    function setUp() public {
        usdc = new MockUSDC();
        tradeTarget = new MockTradeTarget(IERC20(address(usdc)));

        StrategyVault.InitParams memory p = StrategyVault.InitParams({
            asset: IERC20(address(usdc)),
            name: "Momentum Strategy Vault",
            symbol: "msvUSDC",
            admin: admin,
            trader: trader,
            creator: creator,
            platformFeeReceiver: platform,
            creatorFeeReceiver: creator,
            aumCap: AUM_CAP,
            maxDrawdownBps: MAX_DD_BPS,
            performanceFeeBps: CREATOR_FEE_BPS,
            platformCutBps: PLATFORM_CUT_BPS,
            creatorStakeFloor: 2_000 * ONE_USDC,
            creatorStakePctBps: 1_000,                     // 10% of AUM
            withdrawalWindowInterval: 1 days,
            withdrawalWindowDuration: 1 days               // always-open for ergonomic tests
        });

        vault = new StrategyVault(p);

        // Admin allowlists the trade target
        vm.prank(admin);
        vault.setTradeTargetAllowed(address(tradeTarget), true);

        // Fund test users
        usdc.mint(alice, 100_000 * ONE_USDC);
        usdc.mint(bob,   100_000 * ONE_USDC);
        usdc.mint(creator, 50_000 * ONE_USDC);
    }

    // ============================================================
    // Deposit / withdraw basics
    // ============================================================

    function _deposit(address user, uint256 amount) internal returns (uint256 shares) {
        vm.startPrank(user);
        usdc.approve(address(vault), amount);
        shares = vault.deposit(amount, user);
        vm.stopPrank();
    }

    function test_DepositMintsProportionalShares() public {
        uint256 depositAmt = 10_000 * ONE_USDC;
        uint256 shares = _deposit(alice, depositAmt);

        // First depositor gets shares 1:1 with assets (scaled by ERC-4626 decimals offset)
        assertEq(vault.balanceOf(alice), shares);
        assertEq(vault.totalAssets(), depositAmt);
        assertEq(vault.sharePrice(), 1e18, "share price should remain 1e18 on clean deposit");
    }

    function test_WithdrawReturnsProportionalAssets() public {
        uint256 depositAmt = 10_000 * ONE_USDC;
        _deposit(alice, depositAmt);

        vm.prank(alice);
        uint256 assetsOut = vault.redeem(vault.balanceOf(alice), alice, alice);

        assertEq(assetsOut, depositAmt);
        assertEq(usdc.balanceOf(alice), 100_000 * ONE_USDC);
        assertEq(vault.totalAssets(), 0);
    }

    function test_AumCapEnforced() public {
        // Deposit right up to the cap
        usdc.mint(alice, AUM_CAP);
        vm.startPrank(alice);
        usdc.approve(address(vault), AUM_CAP);
        vault.deposit(AUM_CAP, alice);
        vm.stopPrank();

        // Next deposit should revert
        usdc.mint(bob, ONE_USDC);
        vm.startPrank(bob);
        usdc.approve(address(vault), ONE_USDC);
        vm.expectRevert(StrategyVault.AumCapExceeded.selector);
        vault.deposit(ONE_USDC, bob);
        vm.stopPrank();

        assertEq(vault.maxDeposit(bob), 0);
    }

    // ============================================================
    // Role permissions — bot can trade but not withdraw
    // ============================================================

    function test_TraderCannotWithdraw() public {
        _deposit(alice, 10_000 * ONE_USDC);

        // Trader tries to redeem alice's shares — should revert (not the owner, no allowance)
        vm.prank(trader);
        vm.expectRevert(); // OZ ERC4626 reverts on insufficient allowance
        vault.redeem(1, trader, alice);
    }

    function test_TraderCanExecuteTradeOnAllowedTarget() public {
        _deposit(alice, 10_000 * ONE_USDC);

        // Vault approves the target, then trader pulls funds via the mock target
        bytes memory approveCall = abi.encodeWithSelector(IERC20.approve.selector, address(tradeTarget), 1_000 * ONE_USDC);
        vm.prank(trader);
        vault.executeTrade(address(usdc), approveCall, 0);

        bytes memory pullCall = abi.encodeWithSelector(MockTradeTarget.pull.selector, 1_000 * ONE_USDC);
        vm.prank(trader);
        vault.executeTrade(address(tradeTarget), pullCall, 0);

        assertEq(usdc.balanceOf(address(tradeTarget)), 1_000 * ONE_USDC);
        assertEq(vault.totalAssets(), 9_000 * ONE_USDC);
    }

    function test_TraderCannotCallNonAllowlistedTarget() public {
        _deposit(alice, 10_000 * ONE_USDC);

        // Try to call USDC directly without allowlisting it
        bytes memory data = abi.encodeWithSelector(IERC20.transfer.selector, trader, 1_000 * ONE_USDC);
        vm.prank(trader);
        vm.expectRevert(StrategyVault.TradeTargetNotAllowed.selector);
        vault.executeTrade(address(usdc), data, 0); // address(usdc) not allowlisted
    }

    function test_NonTraderCannotExecuteTrade() public {
        bytes memory data = "";
        vm.prank(alice);
        vm.expectRevert(); // AccessControl reverts with role error
        vault.executeTrade(address(tradeTarget), data, 0);
    }

    // ============================================================
    // Drawdown circuit breaker
    // ============================================================

    function test_DrawdownBreakerTripsAndPausesDeposits() public {
        _deposit(alice, 100_000 * ONE_USDC);

        // Approve target, pull funds out, simulate a 25% loss by only returning 75%
        vm.startPrank(trader);
        vault.executeTrade(
            address(usdc),
            abi.encodeWithSelector(IERC20.approve.selector, address(tradeTarget), 100_000 * ONE_USDC),
            0
        );
        vault.executeTrade(
            address(tradeTarget),
            abi.encodeWithSelector(MockTradeTarget.pull.selector, 100_000 * ONE_USDC),
            0
        );
        vm.stopPrank();

        // Push back only 75% — vault now has 75K, share price = 0.75e18, drawdown = 25% > 20%
        vm.prank(address(this));
        tradeTarget.push(address(vault), 75_000 * ONE_USDC);

        vault.pokeBreaker();

        assertTrue(vault.tradingHalted(), "breaker should have tripped");
        assertEq(vault.maxDeposit(bob), 0, "deposits halted while breaker tripped");
    }

    function test_BreakerDoesNotTripBelowThreshold() public {
        _deposit(alice, 100_000 * ONE_USDC);

        vm.startPrank(trader);
        vault.executeTrade(
            address(usdc),
            abi.encodeWithSelector(IERC20.approve.selector, address(tradeTarget), 100_000 * ONE_USDC),
            0
        );
        vault.executeTrade(
            address(tradeTarget),
            abi.encodeWithSelector(MockTradeTarget.pull.selector, 100_000 * ONE_USDC),
            0
        );
        vm.stopPrank();

        // Only 10% loss — under the 20% threshold
        tradeTarget.push(address(vault), 90_000 * ONE_USDC);
        vault.pokeBreaker();

        assertFalse(vault.tradingHalted());
    }

    function test_AdminCanResumeTradingAfterHalt() public {
        _deposit(alice, 100_000 * ONE_USDC);

        vm.startPrank(trader);
        vault.executeTrade(
            address(usdc),
            abi.encodeWithSelector(IERC20.approve.selector, address(tradeTarget), 100_000 * ONE_USDC),
            0
        );
        vault.executeTrade(
            address(tradeTarget),
            abi.encodeWithSelector(MockTradeTarget.pull.selector, 100_000 * ONE_USDC),
            0
        );
        vm.stopPrank();
        tradeTarget.push(address(vault), 70_000 * ONE_USDC); // 30% loss
        vault.pokeBreaker();
        assertTrue(vault.tradingHalted());

        vm.prank(admin);
        vault.resumeTrading();
        assertFalse(vault.tradingHalted());
    }

    // ============================================================
    // High-water mark + fee settlement
    // ============================================================

    function test_HighWaterMarkOnlyMovesUp() public {
        _deposit(alice, 100_000 * ONE_USDC);
        assertEq(vault.highWaterMark(), 1e18);

        // Simulate a 10% gain via direct transfer (cheating, but emulates trade profit hitting the vault)
        usdc.mint(address(vault), 10_000 * ONE_USDC);
        vault.pokeBreaker();
        assertEq(vault.highWaterMark(), 1.1e18);

        // Now simulate a small drawdown — HWM stays at 1.1e18
        vm.prank(address(vault));
        usdc.transfer(address(0xdead), 5_000 * ONE_USDC);
        vault.pokeBreaker();
        assertEq(vault.highWaterMark(), 1.1e18);
    }

    function test_PerformanceFeesSettleAboveHWMOnly() public {
        _deposit(alice, 100_000 * ONE_USDC);

        // 20% profit
        usdc.mint(address(vault), 20_000 * ONE_USDC);

        // Settle fees
        vm.prank(admin);
        vault.settleFees();

        // creator fee on 20K profit at 15% = 3K worth of shares
        // platform fee on 20K profit at 5% = 1K worth of shares
        // After settlement, share price should equal new HWM (no further profit to skim)
        assertGt(vault.balanceOf(creator), 0, "creator should have received fee shares");
        assertGt(vault.balanceOf(platform), 0, "platform should have received fee shares");

        // Settling again with no further profit should revert
        vm.prank(admin);
        vm.expectRevert(StrategyVault.NoProfitToSettle.selector);
        vault.settleFees();
    }

    function test_NoFeesWhenBelowHWM() public {
        _deposit(alice, 100_000 * ONE_USDC);

        // Push HWM up via gain
        usdc.mint(address(vault), 20_000 * ONE_USDC);
        vault.pokeBreaker();
        assertEq(vault.highWaterMark(), 1.2e18);

        // Lose some — share price now below HWM
        vm.prank(address(vault));
        usdc.transfer(address(0xdead), 10_000 * ONE_USDC);

        vm.prank(admin);
        vm.expectRevert(StrategyVault.NoProfitToSettle.selector);
        vault.settleFees();
    }

    // ============================================================
    // Withdrawal windows
    // ============================================================

    function test_WithdrawalBlockedOutsideWindow() public {
        _deposit(alice, 10_000 * ONE_USDC);

        // Move past the window-duration end
        vm.warp(block.timestamp + 2 days);

        assertEq(vault.maxWithdraw(alice), 0);
        vm.prank(alice);
        vm.expectRevert(StrategyVault.WithdrawalWindowClosed.selector);
        vault.redeem(vault.balanceOf(alice), alice, alice);
    }

    function test_AdminOpensNewWindow() public {
        _deposit(alice, 10_000 * ONE_USDC);

        vm.warp(block.timestamp + 2 days);
        // Outside window — withdrawals blocked
        assertFalse(vault.isWithdrawalWindowOpen());

        vm.prank(admin);
        vault.openWithdrawalWindow();

        assertTrue(vault.isWithdrawalWindowOpen());
        vm.prank(alice);
        vault.redeem(vault.balanceOf(alice), alice, alice);
    }

    // ============================================================
    // Creator first-loss check
    // ============================================================

    function test_CreatorStakeOkWhenAboveFloor() public {
        // creator deposits 5K — above the 2K floor. Pct check: AUM = 5K, 10% = 500. Max(500, 2000) = 2000. 5K > 2K = ok
        _deposit(creator, 5_000 * ONE_USDC);
        assertTrue(vault.creatorStakeOk());
    }

    function test_CreatorStakeFailsWhenBelowPctOfAum() public {
        // creator deposits 3K, alice deposits 100K → AUM 103K, 10% = 10.3K, creator has 3K → fails
        _deposit(creator, 3_000 * ONE_USDC);
        _deposit(alice, 100_000 * ONE_USDC);
        assertFalse(vault.creatorStakeOk());

        vm.expectRevert(StrategyVault.InsufficientCreatorStake.selector);
        vault.requireCreatorStake();
    }

    // ============================================================
    // Pause
    // ============================================================

    function test_PauseBlocksDepositsButAllowsWithdrawals() public {
        _deposit(alice, 10_000 * ONE_USDC);

        vm.prank(admin);
        vault.pause();

        // Deposit should revert
        vm.startPrank(bob);
        usdc.approve(address(vault), ONE_USDC);
        vm.expectRevert();
        vault.deposit(ONE_USDC, bob);
        vm.stopPrank();

        // Withdrawal still works
        vm.prank(alice);
        vault.redeem(vault.balanceOf(alice), alice, alice);
        assertEq(vault.totalAssets(), 0);
    }
}
