// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Script, console2} from "forge-std/Script.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {VaultFactory} from "../src/VaultFactory.sol";
import {StrategyVault} from "../src/StrategyVault.sol";
import {MockUSDC} from "../test/mocks/MockUSDC.sol";

/// @notice Deploys VaultFactory and (optionally) a MockUSDC for Polygon Amoy testnet.
///         For mainnet, set USDC_ADDRESS env var to the real USDC address.
///
/// Usage:
///   forge script script/Deploy.s.sol --rpc-url amoy --broadcast \
///     --private-key $ADMIN_PRIVATE_KEY -vvvv
contract Deploy is Script {
    function run() external {
        uint256 pk = vm.envUint("ADMIN_PRIVATE_KEY");
        address admin = vm.addr(pk);

        // Try to read existing USDC; if absent, deploy a MockUSDC for testnet
        address usdc;
        try vm.envAddress("USDC_TESTNET_ADDRESS") returns (address a) {
            usdc = a;
        } catch {
            usdc = address(0);
        }

        vm.startBroadcast(pk);

        if (usdc == address(0)) {
            MockUSDC mock = new MockUSDC();
            usdc = address(mock);
            console2.log("Deployed MockUSDC at", usdc);
        }

        VaultFactory factory = new VaultFactory(admin);
        console2.log("Deployed VaultFactory at", address(factory));
        console2.log("Admin:", admin);
        console2.log("USDC:", usdc);

        vm.stopBroadcast();
    }
}
