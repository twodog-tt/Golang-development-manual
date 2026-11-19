// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {Ownable2Step} from "@openzeppelin/contracts/access/Ownable2Step.sol";
import {Pausable} from "@openzeppelin/contracts/utils/Pausable.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import {EIP712} from "@openzeppelin/contracts/utils/cryptography/EIP712.sol";
import {SignatureChecker} from "@openzeppelin/contracts/utils/cryptography/SignatureChecker.sol";

/// @notice Educational native-asset escrow. No fees, partial fills, proxy, or admin withdrawals.
contract SettlementEscrow is Ownable2Step, Pausable, ReentrancyGuard, EIP712 {
    enum Status {
        None,
        Funded,
        Released,
        Refunded
    }

    struct Escrow {
        address payer;
        address payee;
        uint256 amount;
        uint256 refundAt;
        Status status;
    }

    struct Release {
        bytes32 escrowId;
        address payee;
        uint256 amount;
        uint256 nonce;
        uint256 deadline;
    }

    bytes32 public constant RELEASE_TYPEHASH =
        keccak256("Release(bytes32 escrowId,address payee,uint256 amount,uint256 nonce,uint256 deadline)");
    mapping(bytes32 => Escrow) private escrows;
    mapping(address => uint256) public nonces;
    uint256 public totalLiability;
    uint256 public totalDeposited;
    uint256 public totalReleased;
    uint256 public totalRefunded;

    error InvalidDeposit();
    error AlreadyExists();
    error NotFunded();
    error ReleaseExpired();
    error AuthorizationMismatch();
    error InvalidNonce();
    error InvalidSignature();
    error NotPayer();
    error RefundNotReady();
    error TransferFailed();

    event Deposited(
        bytes32 indexed escrowId,
        address indexed payer,
        address indexed payee,
        uint256 amount,
        uint256 refundAt
    );
    event Released(
        bytes32 indexed escrowId, address indexed payer, address indexed payee, uint256 amount, uint256 nonce
    );
    event Refunded(bytes32 indexed escrowId, address indexed payer, uint256 amount);
    event NonceInvalidated(address indexed payer, uint256 previousNonce, uint256 newNonce);

    constructor(address admin) Ownable(admin) EIP712("SettlementEscrow", "1") {}

    function deposit(bytes32 escrowId, address payee, uint256 refundAt)
        external
        payable
        whenNotPaused
        nonReentrant
    {
        if (escrows[escrowId].status != Status.None) revert AlreadyExists();
        if (
            escrowId == bytes32(0) || payee == address(0) || payee == address(this) || msg.value == 0
                || refundAt <= block.timestamp
        ) {
            revert InvalidDeposit();
        }
        escrows[escrowId] = Escrow(msg.sender, payee, msg.value, refundAt, Status.Funded);
        totalDeposited += msg.value;
        totalLiability += msg.value;
        emit Deposited(escrowId, msg.sender, payee, msg.value, refundAt);
    }

    function release(Release calldata authorization, bytes calldata signature)
        external
        whenNotPaused
        nonReentrant
    {
        Escrow storage escrow = escrows[authorization.escrowId];
        if (escrow.status != Status.Funded) revert NotFunded();
        if (block.timestamp >= escrow.refundAt || block.timestamp > authorization.deadline) {
            revert ReleaseExpired();
        }
        if (authorization.payee != escrow.payee || authorization.amount != escrow.amount) {
            revert AuthorizationMismatch();
        }
        if (authorization.nonce != nonces[escrow.payer]) revert InvalidNonce();
        if (!SignatureChecker.isValidSignatureNow(escrow.payer, releaseDigest(authorization), signature)) {
            revert InvalidSignature();
        }

        nonces[escrow.payer]++;
        escrow.status = Status.Released;
        totalLiability -= escrow.amount;
        totalReleased += escrow.amount;
        emit Released(authorization.escrowId, escrow.payer, escrow.payee, escrow.amount, authorization.nonce);
        _send(escrow.payee, escrow.amount);
    }

    /// @notice Refunds remain available after the deadline, even while paused.
    function refund(bytes32 escrowId) external nonReentrant {
        Escrow storage escrow = escrows[escrowId];
        if (escrow.status != Status.Funded) revert NotFunded();
        if (msg.sender != escrow.payer) revert NotPayer();
        if (block.timestamp < escrow.refundAt) revert RefundNotReady();
        escrow.status = Status.Refunded;
        totalLiability -= escrow.amount;
        totalRefunded += escrow.amount;
        emit Refunded(escrowId, escrow.payer, escrow.amount);
        _send(escrow.payer, escrow.amount);
    }

    function invalidateNonce(uint256 newNonce) external {
        uint256 previous = nonces[msg.sender];
        if (newNonce <= previous) revert InvalidNonce();
        nonces[msg.sender] = newNonce;
        emit NonceInvalidated(msg.sender, previous, newNonce);
    }

    function releaseDigest(Release memory authorization) public view returns (bytes32) {
        return _hashTypedDataV4(
            keccak256(
                abi.encode(
                    RELEASE_TYPEHASH,
                    authorization.escrowId,
                    authorization.payee,
                    authorization.amount,
                    authorization.nonce,
                    authorization.deadline
                )
            )
        );
    }

    function getEscrow(bytes32 escrowId) external view returns (Escrow memory) {
        return escrows[escrowId];
    }

    function pause() external onlyOwner {
        _pause();
    }

    function unpause() external onlyOwner {
        _unpause();
    }

    function _send(address recipient, uint256 amount) private {
        (bool success,) = recipient.call{value: amount}("");
        if (!success) revert TransferFailed();
    }
}
