// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "./MetaforgeBridge.sol";

/// @title MetaforgeGasExchange — wave 44 TESTNET gas exchange
/// @notice Trade surplus testnet gas on one chain for another chain's
/// testnet gas: deposit native testnet coin here (Monad MON / Amoy
/// POL / Base Sepolia ETH / Sepolia ETH), relayer pays out dest-chain
/// gas from that chain's inventory vault with validator attestation.
/// No fees, no profit, testnet only. HONEST LIMIT: the exchange
/// redistributes inventory — it does not create gas. Pools must be
/// seeded by faucets first; empty inventory cannot pay out.
/// Anti-farming: per-address daily payout cap + max single payout.
/// God first.
contract MetaforgeGasExchange is Attested {
    uint256 public nonceCounter;
    uint256 public dailyCap;       // per recipient per UTC day
    uint256 public maxPayout;      // single payout ceiling
    uint256 public lowWater;       // alert threshold
    bytes32 public constant DOMAIN_GAS = keccak256("METAFORGE_GAS_EXCHANGE_V1");

    mapping(uint256 => mapping(address => uint256)) public paidOnDay; // day => recipient => amount
    uint256 public totalDeposited;
    uint256 public totalPaidOut;

    event GasDeposited(address indexed sender, address indexed recipient,
        uint256 amount, uint256 indexed destChain, uint256 nonce);
    event GasPaidOut(address indexed recipient, uint256 amount,
        uint256 indexed sourceChain, uint256 nonce);
    event InventoryLow(uint256 balance, uint256 lowWater);
    event CapsSet(uint256 dailyCap, uint256 maxPayout, uint256 lowWater);

    error InsufficientInventory(uint256 have, uint256 need);
    error DailyCapExceeded();
    error PayoutTooLarge();
    error PayoutFailed();

    constructor(address owner_, address[] memory validators_, uint256 quorum_,
        uint256 dailyCap_, uint256 maxPayout_, uint256 lowWater_)
        Attested(owner_, validators_, quorum_)
    {
        dailyCap = dailyCap_; maxPayout = maxPayout_; lowWater = lowWater_;
    }

    receive() external payable { totalDeposited += msg.value; } // seed inventory

    function inventory() public view returns (uint256) { return address(this).balance; }

    function setCaps(uint256 dailyCap_, uint256 maxPayout_, uint256 lowWater_)
        external onlyOwner
    {
        dailyCap = dailyCap_; maxPayout = maxPayout_; lowWater = lowWater_;
        emit CapsSet(dailyCap_, maxPayout_, lowWater_);
    }

    /// @notice Deposit surplus gas on this chain, request dest gas.
    function depositForGas(address recipient, uint256 destChain)
        external payable notPaused returns (uint256 nonce)
    {
        if (msg.value == 0) revert ZeroAmount();
        if (recipient == address(0)) revert ZeroAddress();
        if (!allowedChain[destChain]) revert ChainNotAllowed(destChain);
        if (msg.value > maxPayout) revert PayoutTooLarge();
        nonce = ++nonceCounter;
        totalDeposited += msg.value;
        emit GasDeposited(msg.sender, recipient, msg.value, destChain, nonce);
    }

    /// @notice Relayer pays dest gas from inventory, quorum-attested,
    /// replay-protected, daily-capped. Amount = deposited amount
    /// (1:1 testnet units, no fee, no price oracle — testnet only).
    function payoutGas(address recipient, uint256 amount, uint256 sourceChain,
        uint256 nonce, bytes[] calldata sigs) external notPaused
    {
        if (amount == 0) revert ZeroAmount();
        if (recipient == address(0)) revert ZeroAddress();
        if (!allowedChain[sourceChain]) revert ChainNotAllowed(sourceChain);
        if (amount > maxPayout) revert PayoutTooLarge();
        uint256 day = block.timestamp / 1 days;
        if (paidOnDay[day][recipient] + amount > dailyCap) revert DailyCapExceeded();
        if (inventory() < amount) revert InsufficientInventory(inventory(), amount);
        _markProcessed(sourceChain, nonce);
        bytes32 digest = attestationDigest(DOMAIN_GAS, sourceChain,
            block.chainid, nonce, recipient, amount);
        _verifyQuorum(digest, sigs);
        paidOnDay[day][recipient] += amount;
        totalPaidOut += amount;
        (bool ok, ) = recipient.call{value: amount}("");
        if (!ok) revert PayoutFailed();
        emit GasPaidOut(recipient, amount, sourceChain, nonce);
        if (inventory() < lowWater) emit InventoryLow(inventory(), lowWater);
    }
}
