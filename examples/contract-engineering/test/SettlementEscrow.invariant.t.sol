// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {SettlementEscrow} from "../src/SettlementEscrow.sol";
import {TestBase} from "./TestBase.sol";

contract EscrowHandler is TestBase {
    SettlementEscrow public immutable escrow;
    uint256 constant PAYER_KEY = 0xA11CE;
    address public immutable payer;
    address constant PAYEE = address(0xB0B);
    bytes32[] private ids;
    uint256 public deposited;
    uint256 public released;
    uint256 public refunded;
    uint256 public donated;

    constructor(SettlementEscrow escrow_) {
        escrow = escrow_;
        payer = vm.addr(PAYER_KEY);
        vm.deal(payer, 100_000 ether);
    }

    function deposit(uint96 raw) external {
        uint256 amount = uint256(raw) % 1 ether + 1;
        bytes32 id = bytes32(ids.length + 1);
        vm.prank(payer);
        escrow.deposit{value: amount}(id, PAYEE, block.timestamp + 1 days);
        ids.push(id);
        deposited += amount;
    }

    function release(uint256 seed) external {
        if (ids.length == 0) return;
        bytes32 id = ids[seed % ids.length];
        SettlementEscrow.Escrow memory order = escrow.getEscrow(id);
        if (order.status != SettlementEscrow.Status.Funded || block.timestamp >= order.refundAt) return;
        SettlementEscrow.Release memory authorization =
            SettlementEscrow.Release(id, PAYEE, order.amount, escrow.nonces(payer), block.timestamp);
        (uint8 v, bytes32 r, bytes32 s) = vm.sign(PAYER_KEY, escrow.releaseDigest(authorization));
        escrow.release(authorization, abi.encodePacked(r, s, v));
        released += order.amount;
    }

    function refund(uint256 seed) external {
        if (ids.length == 0) return;
        bytes32 id = ids[seed % ids.length];
        SettlementEscrow.Escrow memory order = escrow.getEscrow(id);
        if (order.status != SettlementEscrow.Status.Funded) return;
        if (block.timestamp < order.refundAt) vm.warp(order.refundAt);
        vm.prank(payer);
        escrow.refund(id);
        refunded += order.amount;
    }

    function invalidateNonce(uint16 delta) external {
        uint256 nextNonce = escrow.nonces(payer) + uint256(delta) + 1;
        vm.prank(payer);
        escrow.invalidateNonce(nextNonce);
    }

    function donate(uint64 raw) external {
        // Model unsolicited balance increases without adding a protocol deposit.
        uint256 amount = uint256(raw) + 1;
        vm.deal(address(escrow), address(escrow).balance + amount);
        donated += amount;
    }

    function fundedSum() external view returns (uint256 total) {
        for (uint256 i; i < ids.length; i++) {
            SettlementEscrow.Escrow memory order = escrow.getEscrow(ids[i]);
            if (order.status == SettlementEscrow.Status.Funded) total += order.amount;
        }
    }
}

contract SettlementEscrowInvariantTest is TestBase {
    struct FuzzSelector {
        address addr;
        bytes4[] selectors;
    }

    struct FuzzArtifactSelector {
        string artifact;
        bytes4[] selectors;
    }

    struct FuzzInterface {
        address addr;
        string[] artifacts;
    }
    SettlementEscrow escrow;
    EscrowHandler handler;

    function setUp() public {
        vm.warp(1_700_000_000);
        escrow = new SettlementEscrow(address(this));
        handler = new EscrowHandler(escrow);
    }

    function targetContracts() external view returns (address[] memory targets) {
        targets = new address[](1);
        targets[0] = address(handler);
    }

    function targetSelectors() external view returns (FuzzSelector[] memory targets) {
        targets = new FuzzSelector[](1);
        bytes4[] memory selectors = new bytes4[](5);
        selectors[0] = EscrowHandler.deposit.selector;
        selectors[1] = EscrowHandler.release.selector;
        selectors[2] = EscrowHandler.refund.selector;
        selectors[3] = EscrowHandler.invalidateNonce.selector;
        selectors[4] = EscrowHandler.donate.selector;
        targets[0] = FuzzSelector(address(handler), selectors);
    }

    // Remaining discovery hooks read by Forge 1.4.4; target only the handler above.
    function targetArtifacts() external pure returns (string[] memory) {
        return new string[](0);
    }

    function excludeArtifacts() external pure returns (string[] memory) {
        return new string[](0);
    }

    function targetArtifactSelectors() external pure returns (FuzzArtifactSelector[] memory) {
        return new FuzzArtifactSelector[](0);
    }

    function targetInterfaces() external pure returns (FuzzInterface[] memory) {
        return new FuzzInterface[](0);
    }

    function targetSenders() external pure returns (address[] memory) {
        return new address[](0);
    }

    function excludeSenders() external pure returns (address[] memory) {
        return new address[](0);
    }

    function excludeContracts() external pure returns (address[] memory) {
        return new address[](0);
    }

    function excludeSelectors() external pure returns (FuzzSelector[] memory) {
        return new FuzzSelector[](0);
    }

    function invariant_AssetsCoverEveryFundedOrder() public view {
        assertEq(escrow.totalLiability(), handler.fundedSum());
        assertTrue(address(escrow).balance >= handler.fundedSum());
    }

    function invariant_AllDepositsHaveOneAccountingDestination() public view {
        assertEq(handler.deposited(), handler.fundedSum() + handler.released() + handler.refunded());
        assertEq(
            address(escrow).balance,
            handler.deposited() + handler.donated() - handler.released() - handler.refunded()
        );
        assertEq(escrow.totalReleased(), handler.released());
        assertEq(escrow.totalRefunded(), handler.refunded());
    }
}
