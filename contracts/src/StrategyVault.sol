// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ERC4626} from "@openzeppelin/contracts/token/ERC20/extensions/ERC4626.sol";
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import {IERC20Metadata} from "@openzeppelin/contracts/token/ERC20/extensions/IERC20Metadata.sol";
import {AccessControl} from "@openzeppelin/contracts/access/AccessControl.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import {Pausable} from "@openzeppelin/contracts/utils/Pausable.sol";
import {Math} from "@openzeppelin/contracts/utils/math/Math.sol";

/// @title StrategyVault
/// @notice Non-custodial ERC-4626 vault for a single prediction-market trading strategy.
/// @dev    Bot holds TRADER_ROLE — can execute trades against an allowlisted target set,
///         but cannot withdraw funds. Users deposit USDC, receive vault shares, and can
///         withdraw via the standard ERC-4626 interface (subject to withdrawal windows).
contract StrategyVault is ERC4626, AccessControl, ReentrancyGuard, Pausable {
    using SafeERC20 for IERC20;
    using Math for uint256;

    bytes32 public constant TRADER_ROLE = keccak256("TRADER_ROLE");

    uint256 public constant BPS = 10_000;

    // ---------- Risk controls ----------
    uint256 public aumCap;                   // hard cap on totalAssets() at deposit time
    uint256 public maxDrawdownBps;           // e.g. 2000 = 20% drawdown trips the breaker
    uint256 public highWaterMark;            // peak share price (1e18-scaled) — for fees AND breaker
    bool    public tradingHalted;            // breaker tripped — admin must manually resume

    // ---------- Fees ----------
    uint256 public performanceFeeBps;        // tier-set by platform on profits above HWM
    uint256 public platformCutBps;           // separate platform cut of profits
    address public platformFeeReceiver;
    address public creatorFeeReceiver;
    uint256 public lastFeeSettlementSharePrice; // 1e18-scaled price at last settlement

    // ---------- Creator first-loss ----------
    uint256 public creatorStakeFloor;        // absolute USDC floor (e.g. $2,000)
    uint256 public creatorStakePctBps;       // % of AUM creator must hold (e.g. 1000 = 10%)
    address public creator;

    // ---------- Trade execution allowlist ----------
    mapping(address => bool) public allowedTradeTargets;

    // ---------- Withdrawal windows ----------
    uint256 public withdrawalWindowInterval; // seconds between windows
    uint256 public lastWithdrawalWindow;     // timestamp of last opened window
    uint256 public withdrawalWindowDuration; // window stays open this long

    // ---------- Events ----------
    event TradeExecuted(address indexed target, bytes4 selector, uint256 value);
    event TradeTargetAllowed(address indexed target, bool allowed);
    event TradingHalted(uint256 sharePrice, uint256 highWaterMark);
    event TradingResumed(uint256 sharePrice);
    event FeesSettled(uint256 grossProfit, uint256 creatorFee, uint256 platformFee, uint256 newHWM);
    event RiskParamsUpdated(uint256 aumCap, uint256 maxDrawdownBps);
    event WithdrawalWindowOpened(uint256 timestamp, uint256 closesAt);
    event CreatorStakeRequirementUpdated(uint256 stakeFloor, uint256 stakePctBps);

    // ---------- Errors ----------
    error AumCapExceeded();
    error TradingIsHalted();
    error TradeTargetNotAllowed();
    error TradeCallFailed();
    error WithdrawalWindowClosed();
    error InsufficientCreatorStake();
    error NoProfitToSettle();
    error InvalidParam();

    struct InitParams {
        IERC20 asset;                  // underlying USDC
        string name;
        string symbol;
        address admin;                 // platform multisig
        address trader;                // bot wallet
        address creator;
        address platformFeeReceiver;
        address creatorFeeReceiver;
        uint256 aumCap;
        uint256 maxDrawdownBps;
        uint256 performanceFeeBps;
        uint256 platformCutBps;
        uint256 creatorStakeFloor;
        uint256 creatorStakePctBps;
        uint256 withdrawalWindowInterval;
        uint256 withdrawalWindowDuration;
    }

    constructor(InitParams memory p)
        ERC20(p.name, p.symbol)
        ERC4626(p.asset)
    {
        if (p.maxDrawdownBps == 0 || p.maxDrawdownBps > BPS) revert InvalidParam();
        if (p.performanceFeeBps + p.platformCutBps > BPS) revert InvalidParam();
        if (p.admin == address(0) || p.trader == address(0) || p.creator == address(0)) revert InvalidParam();

        _grantRole(DEFAULT_ADMIN_ROLE, p.admin);
        _grantRole(TRADER_ROLE, p.trader);

        aumCap = p.aumCap;
        maxDrawdownBps = p.maxDrawdownBps;
        performanceFeeBps = p.performanceFeeBps;
        platformCutBps = p.platformCutBps;
        platformFeeReceiver = p.platformFeeReceiver;
        creatorFeeReceiver = p.creatorFeeReceiver;
        creator = p.creator;
        creatorStakeFloor = p.creatorStakeFloor;
        creatorStakePctBps = p.creatorStakePctBps;
        withdrawalWindowInterval = p.withdrawalWindowInterval;
        withdrawalWindowDuration = p.withdrawalWindowDuration;

        // initialize HWM at 1.0 share price (1e18) — the ERC-4626 starting price
        highWaterMark = 1e18;
        lastFeeSettlementSharePrice = 1e18;
        lastWithdrawalWindow = block.timestamp;
    }

    // ============================================================
    // Share-price helpers
    // ============================================================

    /// @notice Current share price in underlying-asset units, scaled to 1e18.
    ///         Returns 1e18 when supply is zero (matches ERC-4626 initial price).
    function sharePrice() public view returns (uint256) {
        uint256 supply = totalSupply();
        if (supply == 0) return 1e18;
        return totalAssets().mulDiv(1e18, supply);
    }

    // ============================================================
    // Deposit / withdraw — overrides for caps + breaker + windows
    // ============================================================

    function maxDeposit(address) public view override returns (uint256) {
        if (paused() || tradingHalted) return 0;
        uint256 current = totalAssets();
        if (current >= aumCap) return 0;
        return aumCap - current;
    }

    function maxMint(address receiver) public view override returns (uint256) {
        uint256 maxAssets = maxDeposit(receiver);
        if (maxAssets == 0) return 0;
        return convertToShares(maxAssets);
    }

    /// @dev Withdrawals are allowed even when paused or halted — users must always be
    ///      able to exit. They are gated only by the withdrawal-window schedule.
    function _withdrawalWindowOpen() internal view returns (bool) {
        if (withdrawalWindowDuration == 0) return true; // 0 disables windows
        return block.timestamp <= lastWithdrawalWindow + withdrawalWindowDuration;
    }

    function maxWithdraw(address owner) public view override returns (uint256) {
        if (!_withdrawalWindowOpen()) return 0;
        return super.maxWithdraw(owner);
    }

    function maxRedeem(address owner) public view override returns (uint256) {
        if (!_withdrawalWindowOpen()) return 0;
        return super.maxRedeem(owner);
    }

    function _deposit(address caller, address receiver, uint256 assets, uint256 shares)
        internal
        override
        whenNotPaused
        nonReentrant
    {
        if (tradingHalted) revert TradingIsHalted();
        if (totalAssets() + assets > aumCap) revert AumCapExceeded();
        super._deposit(caller, receiver, assets, shares);
        _checkBreakerAfterAccountingChange();
    }

    function _withdraw(address caller, address receiver, address owner, uint256 assets, uint256 shares)
        internal
        override
        nonReentrant
    {
        if (!_withdrawalWindowOpen()) revert WithdrawalWindowClosed();
        super._withdraw(caller, receiver, owner, assets, shares);
        // Note: HWM is NOT updated on withdrawal — share price is the metric, not absolute AUM.
    }

    // ============================================================
    // Drawdown circuit breaker
    // ============================================================

    /// @dev Trip the breaker if share price has fallen more than maxDrawdownBps below HWM.
    ///      Called after any accounting-changing operation. Idempotent — safe to call freely.
    function _checkBreakerAfterAccountingChange() internal {
        uint256 sp = sharePrice();
        if (sp >= highWaterMark) {
            // bump HWM upward only — never reset on the way down
            highWaterMark = sp;
            return;
        }
        uint256 dropBps = (highWaterMark - sp).mulDiv(BPS, highWaterMark);
        if (dropBps >= maxDrawdownBps && !tradingHalted) {
            tradingHalted = true;
            emit TradingHalted(sp, highWaterMark);
        }
    }

    /// @notice Anyone can poke the breaker — useful if external losses (e.g. unrealized
    ///         on Polymarket) move totalAssets() without going through deposit/withdraw.
    function pokeBreaker() external {
        _checkBreakerAfterAccountingChange();
    }

    /// @notice Admin manually resumes trading after a halt.
    function resumeTrading() external onlyRole(DEFAULT_ADMIN_ROLE) {
        tradingHalted = false;
        emit TradingResumed(sharePrice());
    }

    // ============================================================
    // Trade execution (bot surface)
    // ============================================================

    function setTradeTargetAllowed(address target, bool allowed) external onlyRole(DEFAULT_ADMIN_ROLE) {
        allowedTradeTargets[target] = allowed;
        emit TradeTargetAllowed(target, allowed);
    }

    /// @notice Bot calls this to interact with allowed external contracts (e.g. Polymarket CTF Exchange).
    /// @dev    Funds can only leave via the underlying asset's transfer/approve flow controlled by the
    ///         allowlisted target. This is the entire reason for the allowlist — never add an arbitrary
    ///         contract that could redirect funds.
    function executeTrade(address target, bytes calldata data, uint256 value)
        external
        onlyRole(TRADER_ROLE)
        whenNotPaused
        nonReentrant
        returns (bytes memory result)
    {
        if (tradingHalted) revert TradingIsHalted();
        if (!allowedTradeTargets[target]) revert TradeTargetNotAllowed();

        bool ok;
        (ok, result) = target.call{value: value}(data);
        if (!ok) revert TradeCallFailed();

        bytes4 selector = data.length >= 4 ? bytes4(data[:4]) : bytes4(0);
        emit TradeExecuted(target, selector, value);

        _checkBreakerAfterAccountingChange();
    }

    // ============================================================
    // Fee settlement (high-water mark)
    // ============================================================

    /// @notice Admin settles fees at end of period. Performance fee accrues only on the
    ///         delta between current share price and the previous HWM (true high-water mark).
    /// @dev    Fees are paid by minting new shares to fee receivers — diluting existing holders
    ///         in proportion to the realized profit. This avoids needing the vault to hold idle
    ///         USDC for fee payouts.
    function settleFees() external onlyRole(DEFAULT_ADMIN_ROLE) nonReentrant {
        uint256 sp = sharePrice();
        if (sp <= highWaterMark) revert NoProfitToSettle();

        uint256 supply = totalSupply();
        // Profit in asset terms across the whole vault, above HWM
        uint256 grossProfit = (sp - highWaterMark).mulDiv(supply, 1e18);

        uint256 creatorFee = grossProfit.mulDiv(performanceFeeBps, BPS);
        uint256 platformFee = grossProfit.mulDiv(platformCutBps, BPS);
        uint256 totalFee = creatorFee + platformFee;

        // Mint shares worth `totalFee` of underlying at current price to fee receivers.
        // shares = fee * supply / (totalAssets - fee) — standard ERC-4626 dilution math.
        // Using OZ's _convertToShares with rounding-down for the *post-fee* supply gives
        // the receiver shares that represent exactly `fee` worth of assets at current price.
        uint256 totalAssetsBefore = totalAssets();
        if (totalFee > 0 && totalAssetsBefore > totalFee) {
            uint256 creatorShares = creatorFee.mulDiv(supply, totalAssetsBefore - totalFee, Math.Rounding.Floor);
            uint256 platformShares = platformFee.mulDiv(supply, totalAssetsBefore - totalFee, Math.Rounding.Floor);
            if (creatorShares > 0) _mint(creatorFeeReceiver, creatorShares);
            if (platformShares > 0) _mint(platformFeeReceiver, platformShares);
        }

        // New HWM = post-mint share price (which equals pre-mint HWM-corrected price minus fee dilution)
        highWaterMark = sharePrice();
        lastFeeSettlementSharePrice = highWaterMark;

        emit FeesSettled(grossProfit, creatorFee, platformFee, highWaterMark);
    }

    // ============================================================
    // Creator first-loss enforcement
    // ============================================================

    /// @notice Verify the creator currently holds enough shares to satisfy first-loss requirement.
    /// @dev    Required value (in assets) = max(creatorStakeFloor, totalAssets * creatorStakePctBps / BPS).
    ///         View-only — used by the factory at creation time and by the admin for monitoring.
    ///         Not enforced on every deposit (would create a chicken-and-egg problem at vault open).
    function creatorStakeOk() public view returns (bool) {
        uint256 creatorAssets = convertToAssets(balanceOf(creator));
        uint256 pctRequirement = totalAssets().mulDiv(creatorStakePctBps, BPS);
        uint256 required = pctRequirement > creatorStakeFloor ? pctRequirement : creatorStakeFloor;
        return creatorAssets >= required;
    }

    function requireCreatorStake() external view {
        if (!creatorStakeOk()) revert InsufficientCreatorStake();
    }

    // ============================================================
    // Withdrawal windows
    // ============================================================

    /// @notice Admin opens a fresh withdrawal window. Designed to be called by Celery on schedule.
    function openWithdrawalWindow() external onlyRole(DEFAULT_ADMIN_ROLE) {
        if (block.timestamp < lastWithdrawalWindow + withdrawalWindowInterval) revert InvalidParam();
        lastWithdrawalWindow = block.timestamp;
        emit WithdrawalWindowOpened(block.timestamp, block.timestamp + withdrawalWindowDuration);
    }

    function isWithdrawalWindowOpen() external view returns (bool) {
        return _withdrawalWindowOpen();
    }

    // ============================================================
    // Admin setters
    // ============================================================

    function setRiskParams(uint256 _aumCap, uint256 _maxDrawdownBps) external onlyRole(DEFAULT_ADMIN_ROLE) {
        if (_maxDrawdownBps == 0 || _maxDrawdownBps > BPS) revert InvalidParam();
        aumCap = _aumCap;
        maxDrawdownBps = _maxDrawdownBps;
        emit RiskParamsUpdated(_aumCap, _maxDrawdownBps);
    }

    function setFeeParams(uint256 _performanceFeeBps, uint256 _platformCutBps)
        external
        onlyRole(DEFAULT_ADMIN_ROLE)
    {
        if (_performanceFeeBps + _platformCutBps > BPS) revert InvalidParam();
        performanceFeeBps = _performanceFeeBps;
        platformCutBps = _platformCutBps;
    }

    function setCreatorStakeRequirement(uint256 _floor, uint256 _pctBps) external onlyRole(DEFAULT_ADMIN_ROLE) {
        if (_pctBps > BPS) revert InvalidParam();
        creatorStakeFloor = _floor;
        creatorStakePctBps = _pctBps;
        emit CreatorStakeRequirementUpdated(_floor, _pctBps);
    }

    function pause() external onlyRole(DEFAULT_ADMIN_ROLE) {
        _pause();
    }

    function unpause() external onlyRole(DEFAULT_ADMIN_ROLE) {
        _unpause();
    }

    function setTrader(address newTrader) external onlyRole(DEFAULT_ADMIN_ROLE) {
        if (newTrader == address(0)) revert InvalidParam();
        // Revoke from all current trader-role members would require enumerable role; for MVP,
        // admin should call revokeRole on the old trader externally if rotating.
        _grantRole(TRADER_ROLE, newTrader);
    }

    receive() external payable {}
}
