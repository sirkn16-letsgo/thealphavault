// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {AccessControl} from "@openzeppelin/contracts/access/AccessControl.sol";
import {StrategyVault} from "./StrategyVault.sol";

/// @title VaultFactory
/// @notice Admin-only deployer + registry for StrategyVault instances.
contract VaultFactory is AccessControl {
    bytes32 public constant DEPLOYER_ROLE = keccak256("DEPLOYER_ROLE");

    address[] public vaults;
    mapping(string => address) public vaultByName;
    mapping(address => bool) public isVault;

    event VaultDeployed(address indexed vault, string name, address indexed trader, address indexed creator);

    error VaultNameTaken();
    error InvalidParam();

    constructor(address admin) {
        if (admin == address(0)) revert InvalidParam();
        _grantRole(DEFAULT_ADMIN_ROLE, admin);
        _grantRole(DEPLOYER_ROLE, admin);
    }

    function deployVault(StrategyVault.InitParams memory params)
        external
        onlyRole(DEPLOYER_ROLE)
        returns (address vault)
    {
        if (vaultByName[params.name] != address(0)) revert VaultNameTaken();

        StrategyVault v = new StrategyVault(params);
        vault = address(v);

        vaults.push(vault);
        vaultByName[params.name] = vault;
        isVault[vault] = true;

        emit VaultDeployed(vault, params.name, params.trader, params.creator);
    }

    function vaultsCount() external view returns (uint256) {
        return vaults.length;
    }

    function allVaults() external view returns (address[] memory) {
        return vaults;
    }
}
