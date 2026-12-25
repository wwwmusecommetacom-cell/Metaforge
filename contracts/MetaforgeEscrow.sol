// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title MetaforgeEscrow — wave 39 TESTNET escrow
/// @notice Arbiter pattern reimplemented from Alchemy escrow-hardhat
/// (ISC): depositor funds, arbiter approves release to beneficiary.
/// Hardened: one-shot settlement, refund path to depositor if arbiter
/// rejects, reentrancy-safe state-before-transfer. Testnet only,
/// no real funds. God first.
contract MetaforgeEscrow {
    address public immutable arbiter;
    address public immutable beneficiary;
    address public immutable depositor;
    bool public settled;
    bool public approved;

    event Approved(uint256 amount);
    event Refunded(uint256 amount);

    error NotArbiter();
    error AlreadySettled();
    error TransferFailed();
    error ZeroAddress();

    constructor(address arbiter_, address beneficiary_) payable {
        if (arbiter_ == address(0) || beneficiary_ == address(0))
            revert ZeroAddress();
        arbiter = arbiter_;
        beneficiary = beneficiary_;
        depositor = msg.sender;
    }

    function approve() external {
        if (msg.sender != arbiter) revert NotArbiter();
        if (settled) revert AlreadySettled();
        settled = true;
        approved = true;
        uint256 amount = address(this).balance;
        (bool sent, ) = payable(beneficiary).call{value: amount}("");
        if (!sent) revert TransferFailed();
        emit Approved(amount);
    }

    function refund() external {
        if (msg.sender != arbiter) revert NotArbiter();
        if (settled) revert AlreadySettled();
        settled = true;
        uint256 amount = address(this).balance;
        (bool sent, ) = payable(depositor).call{value: amount}("");
        if (!sent) revert TransferFailed();
        emit Refunded(amount);
    }
}
