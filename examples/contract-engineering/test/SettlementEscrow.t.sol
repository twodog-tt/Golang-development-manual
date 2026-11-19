// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {SettlementEscrow} from "../src/SettlementEscrow.sol";
import {ECDSA} from "@openzeppelin/contracts/utils/cryptography/ECDSA.sol";
import {TestBase, Vm} from "./TestBase.sol";

contract RejectPayment {
    receive() external payable {
        revert("reject");
    }
}

contract ReenterPayment {
    SettlementEscrow public escrow;
    SettlementEscrow.Release private authorization;
    bytes private signature;
    bool public rejected;

    function arm(SettlementEscrow target, SettlementEscrow.Release memory auth, bytes memory sig) external {
        escrow = target;
        authorization = auth;
        signature = sig;
    }

    receive() external payable {
        try escrow.release(authorization, signature) {
            revert("unexpected reentry");
        } catch (bytes memory reason) {
            require(bytes4(reason) == bytes4(keccak256("ReentrancyGuardReentrantCall()")), "wrong rejection");
            rejected = true;
        }
    }
}

contract ContractPayer {
    address immutable signer;
    bool public revoked;

    constructor(address signer_) {
        signer = signer_;
    }

    function setRevoked(bool value) external {
        revoked = value; // Test fixture, not a wallet implementation.
    }

    function fund(SettlementEscrow escrow, bytes32 id, address payee, uint256 refundAt) external payable {
        escrow.deposit{value: msg.value}(id, payee, refundAt);
    }

    function isValidSignature(bytes32 digest, bytes memory signature) external view returns (bytes4) {
        return
            !revoked && ECDSA.recover(digest, signature) == signer ? bytes4(0x1626ba7e) : bytes4(0xffffffff);
    }
    receive() external payable {}
}

contract SettlementEscrowTest is TestBase {
    SettlementEscrow escrow;
    uint256 constant PAYER_KEY = 0xA11CE;
    address payer;
    address constant PAYEE = address(0xB0B);
    address constant RELAYER = address(0xCAFE);
    bytes32 constant ID = keccak256("order-1");

    function setUp() public {
        vm.warp(1_700_000_000);
        vm.chainId(31337);
        payer = vm.addr(PAYER_KEY);
        vm.deal(payer, 1000 ether);
        escrow = new SettlementEscrow(address(this));
    }

    function fund(address payee, uint256 amount) internal {
        vm.prank(payer);
        escrow.deposit{value: amount}(ID, payee, block.timestamp + 1 days);
    }

    function auth(address payee, uint256 amount) internal view returns (SettlementEscrow.Release memory) {
        return SettlementEscrow.Release(ID, payee, amount, escrow.nonces(payer), block.timestamp + 1 hours);
    }

    function sign(SettlementEscrow target, SettlementEscrow.Release memory authorization)
        internal
        returns (bytes memory)
    {
        (uint8 v, bytes32 r, bytes32 s) = vm.sign(PAYER_KEY, target.releaseDigest(authorization));
        return abi.encodePacked(r, s, v);
    }

    function testReleasePaysOnlyBoundPayeeAndEmitsEvidence() public {
        fund(PAYEE, 1 ether);
        SettlementEscrow.Release memory authorization = auth(PAYEE, 1 ether);
        bytes memory signature = sign(escrow, authorization);
        vm.recordLogs();
        vm.prank(RELAYER);
        escrow.release(authorization, signature);
        Vm.Log[] memory logs = vm.getRecordedLogs();
        assertEq(logs.length, 1);
        assertEq(logs[0].emitter, address(escrow));
        assertEq(logs[0].topics[0], keccak256("Released(bytes32,address,address,uint256,uint256)"));
        assertEq(logs[0].topics[1], ID);
        assertEq(logs[0].topics[2], bytes32(uint256(uint160(payer))));
        assertEq(logs[0].topics[3], bytes32(uint256(uint160(PAYEE))));
        (uint256 amount, uint256 nonce) = abi.decode(logs[0].data, (uint256, uint256));
        assertEq(amount, 1 ether);
        assertEq(nonce, 0);
        assertEq(PAYEE.balance, 1 ether);
        assertEq(RELAYER.balance, 0);
        assertEq(escrow.totalLiability(), 0);
        assertEq(escrow.nonces(payer), 1);
        assertEq(uint256(escrow.getEscrow(ID).status), uint256(SettlementEscrow.Status.Released));
    }

    function testReplayCannotPayTwice() public {
        fund(PAYEE, 1 ether);
        SettlementEscrow.Release memory authorization = auth(PAYEE, 1 ether);
        bytes memory signature = sign(escrow, authorization);
        escrow.release(authorization, signature);
        vm.expectRevert(SettlementEscrow.NotFunded.selector);
        escrow.release(authorization, signature);
        assertEq(PAYEE.balance, 1 ether);
    }

    function testCannotRedirectOrChangeAmount() public {
        fund(PAYEE, 1 ether);
        SettlementEscrow.Release memory authorization = auth(RELAYER, 1 ether);
        vm.expectRevert(SettlementEscrow.AuthorizationMismatch.selector);
        escrow.release(authorization, "");
        authorization = auth(PAYEE, 2 ether);
        vm.expectRevert(SettlementEscrow.AuthorizationMismatch.selector);
        escrow.release(authorization, "");
    }

    function testWrongSignerRejected() public {
        fund(PAYEE, 1 ether);
        SettlementEscrow.Release memory authorization = auth(PAYEE, 1 ether);
        (uint8 v, bytes32 r, bytes32 s) = vm.sign(0xBAD, escrow.releaseDigest(authorization));
        vm.expectRevert(SettlementEscrow.InvalidSignature.selector);
        escrow.release(authorization, abi.encodePacked(r, s, v));
    }

    function testSignatureCannotCrossChain() public {
        fund(PAYEE, 1 ether);
        SettlementEscrow.Release memory authorization = auth(PAYEE, 1 ether);
        bytes memory signature = sign(escrow, authorization);
        vm.chainId(31338);
        vm.expectRevert(SettlementEscrow.InvalidSignature.selector);
        escrow.release(authorization, signature);
    }

    function testSignatureCannotCrossContract() public {
        fund(PAYEE, 1 ether);
        SettlementEscrow.Release memory authorization = auth(PAYEE, 1 ether);
        bytes memory signature = sign(escrow, authorization);
        SettlementEscrow other = new SettlementEscrow(address(this));
        vm.prank(payer);
        other.deposit{value: 1 ether}(ID, PAYEE, block.timestamp + 1 days);
        vm.expectRevert(SettlementEscrow.InvalidSignature.selector);
        other.release(authorization, signature);
    }

    function testExpiredSignatureRejectedWithoutConsumingNonce() public {
        fund(PAYEE, 1 ether);
        SettlementEscrow.Release memory authorization = auth(PAYEE, 1 ether);
        bytes memory signature = sign(escrow, authorization);
        vm.warp(authorization.deadline + 1);
        vm.expectRevert(SettlementEscrow.ReleaseExpired.selector);
        escrow.release(authorization, signature);
        assertEq(escrow.nonces(payer), 0);
    }

    function testInvalidateNonceRevokesPendingSignature() public {
        fund(PAYEE, 1 ether);
        SettlementEscrow.Release memory authorization = auth(PAYEE, 1 ether);
        bytes memory signature = sign(escrow, authorization);
        vm.prank(payer);
        escrow.invalidateNonce(5);
        vm.expectRevert(SettlementEscrow.InvalidNonce.selector);
        escrow.release(authorization, signature);
        authorization.nonce = 5;
        signature = sign(escrow, authorization);
        escrow.release(authorization, signature);
        assertEq(escrow.nonces(payer), 6);
    }

    function testCannotDecreaseNonce() public {
        vm.prank(payer);
        escrow.invalidateNonce(5);
        vm.prank(payer);
        vm.expectRevert(SettlementEscrow.InvalidNonce.selector);
        escrow.invalidateNonce(4);
    }

    function testRefundBoundaryHasNoOverlapWithRelease() public {
        fund(PAYEE, 1 ether);
        SettlementEscrow.Release memory authorization = auth(PAYEE, 1 ether);
        authorization.deadline = block.timestamp + 2 days;
        bytes memory signature = sign(escrow, authorization);
        vm.prank(payer);
        vm.expectRevert(SettlementEscrow.RefundNotReady.selector);
        escrow.refund(ID);
        vm.warp(escrow.getEscrow(ID).refundAt);
        vm.expectRevert(SettlementEscrow.ReleaseExpired.selector);
        escrow.release(authorization, signature);
        vm.prank(payer);
        escrow.refund(ID);
        assertEq(payer.balance, 1000 ether);
        vm.prank(payer);
        vm.expectRevert(SettlementEscrow.NotFunded.selector);
        escrow.refund(ID);
    }

    function testOwnerCannotRefundUserFunds() public {
        fund(PAYEE, 1 ether);
        vm.warp(escrow.getEscrow(ID).refundAt);
        vm.expectRevert(SettlementEscrow.NotPayer.selector);
        escrow.refund(ID);
    }

    function testPausedContractPreservesExpiredRefund() public {
        fund(PAYEE, 1 ether);
        escrow.pause();
        SettlementEscrow.Release memory authorization = auth(PAYEE, 1 ether);
        vm.expectRevert(bytes4(keccak256("EnforcedPause()")));
        escrow.release(authorization, "");
        vm.prank(payer);
        vm.expectRevert(bytes4(keccak256("EnforcedPause()")));
        escrow.deposit{value: 1 ether}(keccak256("new"), PAYEE, block.timestamp + 1 days);
        vm.warp(escrow.getEscrow(ID).refundAt);
        vm.prank(payer);
        escrow.refund(ID);
        assertEq(escrow.totalLiability(), 0);
    }

    function testPauseOnlyOwnerAndTwoStepTransfer() public {
        vm.prank(RELAYER);
        vm.expectRevert(abi.encodeWithSignature("OwnableUnauthorizedAccount(address)", RELAYER));
        escrow.pause();
        escrow.transferOwnership(RELAYER);
        assertEq(escrow.owner(), address(this));
        assertEq(escrow.pendingOwner(), RELAYER);
        vm.prank(RELAYER);
        escrow.acceptOwnership();
        vm.prank(RELAYER);
        escrow.pause();
        assertTrue(escrow.paused());
    }

    function testRecipientFailureRollsBackStatusNonceAndLiability() public {
        address reject = address(new RejectPayment());
        fund(reject, 1 ether);
        SettlementEscrow.Release memory authorization = auth(reject, 1 ether);
        bytes memory signature = sign(escrow, authorization);
        vm.expectRevert(SettlementEscrow.TransferFailed.selector);
        escrow.release(authorization, signature);
        assertEq(uint256(escrow.getEscrow(ID).status), uint256(SettlementEscrow.Status.Funded));
        assertEq(escrow.totalLiability(), 1 ether);
        assertEq(escrow.totalReleased(), 0);
        assertEq(escrow.nonces(payer), 0);
    }

    function testMaliciousCallbackCannotReenterRelease() public {
        ReenterPayment recipient = new ReenterPayment();
        fund(address(recipient), 1 ether);
        SettlementEscrow.Release memory authorization = auth(address(recipient), 1 ether);
        bytes memory signature = sign(escrow, authorization);
        recipient.arm(escrow, authorization, signature);
        escrow.release(authorization, signature);
        assertTrue(recipient.rejected());
        assertEq(address(recipient).balance, 1 ether);
        assertEq(escrow.totalReleased(), 1 ether);
    }

    function testContractWalletValidityCheckedAtExecution() public {
        ContractPayer wallet = new ContractPayer(payer);
        vm.deal(address(this), 1 ether);
        wallet.fund{value: 1 ether}(escrow, ID, PAYEE, block.timestamp + 1 days);
        SettlementEscrow.Release memory authorization = auth(PAYEE, 1 ether);
        bytes memory signature = sign(escrow, authorization);
        wallet.setRevoked(true);
        vm.expectRevert(SettlementEscrow.InvalidSignature.selector);
        escrow.release(authorization, signature);
        wallet.setRevoked(false);
        escrow.release(authorization, signature);
        assertEq(escrow.nonces(address(wallet)), 1);
    }

    function testDuplicateIdCannotReplaceOrReopenOrder() public {
        fund(PAYEE, 1 ether);
        vm.prank(payer);
        vm.expectRevert(SettlementEscrow.AlreadyExists.selector);
        escrow.deposit{value: 1 ether}(ID, RELAYER, block.timestamp + 2 days);
        SettlementEscrow.Release memory authorization = auth(PAYEE, 1 ether);
        escrow.release(authorization, sign(escrow, authorization));
        vm.prank(payer);
        vm.expectRevert(SettlementEscrow.AlreadyExists.selector);
        escrow.deposit{value: 1 ether}(ID, PAYEE, block.timestamp + 1 days);
    }

    function testInvalidDepositsRejected() public {
        vm.prank(payer);
        vm.expectRevert(SettlementEscrow.InvalidDeposit.selector);
        escrow.deposit(ID, PAYEE, block.timestamp + 1 days);
        vm.prank(payer);
        vm.expectRevert(SettlementEscrow.InvalidDeposit.selector);
        escrow.deposit{value: 1 ether}(ID, address(0), block.timestamp + 1 days);
        vm.prank(payer);
        vm.expectRevert(SettlementEscrow.InvalidDeposit.selector);
        escrow.deposit{value: 1 ether}(ID, PAYEE, block.timestamp);
    }

    function testFuzz_ReleaseConservesAssets(uint96 raw) public {
        uint256 amount = uint256(raw) % 100 ether + 1;
        fund(PAYEE, amount);
        SettlementEscrow.Release memory authorization = auth(PAYEE, amount);
        escrow.release(authorization, sign(escrow, authorization));
        assertEq(escrow.totalDeposited(), amount);
        assertEq(PAYEE.balance, amount);
        assertEq(address(escrow).balance, 0);
        assertEq(escrow.totalLiability() + escrow.totalReleased() + escrow.totalRefunded(), amount);
    }

    function testFuzz_RefundConservesAssets(uint96 raw) public {
        uint256 amount = uint256(raw) % 100 ether + 1;
        fund(PAYEE, amount);
        vm.warp(escrow.getEscrow(ID).refundAt);
        vm.prank(payer);
        escrow.refund(ID);
        assertEq(payer.balance, 1000 ether);
        assertEq(escrow.totalRefunded(), amount);
        assertEq(escrow.totalLiability(), 0);
    }
}
