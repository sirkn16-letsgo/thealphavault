// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {VaultFactory} from "../src/VaultFactory.sol";
import {StrategyVault} from "../src/StrategyVault.sol";
import {MockUSDC} from "./mocks/MockUSDC.sol";

contract VaultFactoryTest is Test {
    VaultFactory internal factory;
    MockUSDC internal usdc;

    address internal admin = address(0xA11CE);
    address internal trader = address(0xB07);
    address internal creator = address(0xC0DE);
    address internal platform = address(0xFEE);
    address internal stranger = address(0xBAD);

    function setUp() public {
        usdc = new MockUSDC();
        factory = new VaultFactory(admin);
    }

    function _params(string memory name) internal view returns (StrategyVault.InitParams memory) {
        return StrategyVault.InitParams({
            asset: IERC20(address(usdc)),
            name: name,
            symbol: "svUSDC",
            admin: admin,
            trader: trader,
            creator: creator,
            platformFeeReceiver: platform,
            creatorFeeReceiver: creator,
            aumCap: 1_000_000e6,
            maxDrawdownBps: 2_000,
            performanceFeeBps: 1_500,
            platformCutBps: 500,
            creatorStakeFloor: 2_000e6,
            creatorStakePctBps: 1_000,
            withdrawalWindowInterval: 1 days,
            withdrawalWindowDuration: 1 days
        });
    }

    function test_AdminCanDeployVault() public {
        vm.prank(admin);
        address v = factory.deployVault(_params("Strat A"));

        assertTrue(factory.isVault(v));
        assertEq(factory.vaultByName("Strat A"), v);
        assertEq(factory.vaultsCount(), 1);
    }

    function test_NonAdminCannotDeploy() public {
        vm.prank(stranger);
        vm.expectRevert(); // AccessControl revert
        factory.deployVault(_params("Strat B"));
    }

    function test_CannotDeployDuplicateName() public {
        vm.startPrank(admin);
        factory.deployVault(_params("Same Name"));
        vm.expectRevert(VaultFactory.VaultNameTaken.selector);
        factory.deployVault(_params("Same Name"));
        vm.stopPrank();
    }

    function test_RegistryListsAllDeployedVaults() public {
        vm.startPrank(admin);
        factory.deployVault(_params("A"));
        factory.deployVault(_params("B"));
        factory.deployVault(_params("C"));
        vm.stopPrank();

        address[] memory all = factory.allVaults();
        assertEq(all.length, 3);
    }
}
