// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Script, console2} from "forge-std/Script.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {VaultFactory} from "../src/VaultFactory.sol";
import {StrategyVault} from "../src/StrategyVault.sol";

/// @notice Deploys a single StrategyVault via the factory.
///         Reads parameters from env vars so the same script can deploy any strategy.
///
/// Required env vars:
///   ADMIN_PRIVATE_KEY, VAULT_FACTORY_ADDRESS, USDC_ADDRESS,
///   STRATEGY_NAME, STRATEGY_SYMBOL, BOT_WALLET_ADDRESS, CREATOR_ADDRESS,
///   PLATFORM_FEE_RECEIVER, AUM_CAP, PERF_FEE_BPS, PLATFORM_CUT_BPS
contract DeployStrategy is Script {
    function run() external {
        uint256 pk = vm.envUint("ADMIN_PRIVATE_KEY");
        VaultFactory factory = VaultFactory(vm.envAddress("VAULT_FACTORY_ADDRESS"));

        StrategyVault.InitParams memory p = StrategyVault.InitParams({
            asset: IERC20(vm.envAddress("USDC_ADDRESS")),
            name: vm.envString("STRATEGY_NAME"),
            symbol: vm.envString("STRATEGY_SYMBOL"),
            admin: vm.addr(pk),
            trader: vm.envAddress("BOT_WALLET_ADDRESS"),
            creator: vm.envAddress("CREATOR_ADDRESS"),
            platformFeeReceiver: vm.envAddress("PLATFORM_FEE_RECEIVER"),
            creatorFeeReceiver: vm.envAddress("CREATOR_ADDRESS"),
            aumCap: vm.envUint("AUM_CAP"),
            maxDrawdownBps: 2_000,
            performanceFeeBps: vm.envUint("PERF_FEE_BPS"),
            platformCutBps: vm.envUint("PLATFORM_CUT_BPS"),
            creatorStakeFloor: 2_000e6,
            creatorStakePctBps: 1_000,
            withdrawalWindowInterval: 1 days,
            withdrawalWindowDuration: 4 hours
        });

        vm.startBroadcast(pk);
        address vault = factory.deployVault(p);
        vm.stopBroadcast();

        console2.log("Deployed StrategyVault at", vault);
    }
}
