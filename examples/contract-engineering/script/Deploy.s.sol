// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {SettlementEscrow} from "../src/SettlementEscrow.sol";

interface ScriptVm {
    function envAddress(string calldata name) external returns (address);
    function startBroadcast() external;
    function stopBroadcast() external;
}

/// @notice Local-only deployment, using the signer supplied by Forge (no embedded private key).
contract Deploy {
    ScriptVm constant vm = ScriptVm(address(uint160(uint256(keccak256("hevm cheat code")))));

    function run() external returns (SettlementEscrow escrow) {
        require(block.chainid == 31337, "local chain only");
        address admin = vm.envAddress("ESCROW_ADMIN");
        vm.startBroadcast();
        escrow = new SettlementEscrow(admin);
        vm.stopBroadcast();
        require(
            escrow.owner() == admin && escrow.totalLiability() == 0 && !escrow.paused(),
            "post-deploy mismatch"
        );
    }
}
