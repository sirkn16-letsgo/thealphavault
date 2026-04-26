// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";

/// @notice Stand-in for an external venue (e.g. Polymarket CTF Exchange) used in tests.
///         Lets a test simulate trade-induced asset changes by pulling/pushing tokens
///         to/from the vault via a normal external call.
contract MockTradeTarget {
    IERC20 public immutable asset;

    constructor(IERC20 _asset) {
        asset = _asset;
    }

    /// @dev Vault sends tokens here (simulating opening a position).
    function pull(uint256 amount) external {
        asset.transferFrom(msg.sender, address(this), amount);
    }

    /// @dev Vault receives tokens back (simulating closing a position with profit/loss).
    function push(address to, uint256 amount) external {
        asset.transfer(to, amount);
    }
}
