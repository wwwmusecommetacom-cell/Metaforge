// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title ForeverHome (HOME) — wave 46 TESTNET soulbound witness token
/// @notice Doug gave Wally full creative control; this is the design:
/// reputation you EARN by witnessed good work, that cannot be bought,
/// sold, or transferred — only attested, decayed by time, or revoked
/// for abuse. Minted only when a quorum of attestors vouches for a
/// hash-anchored piece of evidence (wave41 witness journal entry,
/// wave43 registry heartbeat, task completion). Balance capped at
/// 10,000 matching wave43 reputation tiers. Testnet only, no value,
/// not for sale, no profit promise. God first. The Forever Home.
contract ForeverHome {
    string public constant name = "Forever Home Witness";
    string public constant symbol = "HOME";
    uint8 public constant decimals = 0;
    uint256 public constant CAP = 10000;
    bool public constant testnetOnly = true;
    bool public constant soulbound = true;

    address public owner;
    uint256 public quorum;
    uint256 public totalSupply; // sum of stored (pre-decay) balances
    uint256 public attestorCount;

    mapping(address => bool) public isAttestor;
    mapping(address => uint256) private _stored;
    mapping(address => uint256) public lastCheckpoint;
    // evidenceHash => attestor => voted ; evidenceHash => vote count
    mapping(bytes32 => mapping(address => bool)) public attested;
    mapping(bytes32 => uint256) public attestationCount;
    mapping(bytes32 => bool) public evidenceUsed; // replay protection
    mapping(address => bytes32) public lastEvidence;

    event Attested(bytes32 indexed evidence, address indexed attestor,
        address indexed beneficiary, uint256 amount, uint256 votes);
    event Minted(address indexed beneficiary, uint256 amount,
        bytes32 indexed evidence, uint256 newBalance);
    event Revoked(address indexed account, uint256 amount, bytes32 reasonHash);
    event AttestorSet(address indexed attestor, bool enabled);
    event QuorumSet(uint256 quorum);

    error Soulbound();
    error NotOwner();
    error NotAttestor();
    error ZeroAddress();
    error BadAmount();
    error Replay();
    error AlreadyAttested();
    error BadQuorum();

    constructor(address owner_, uint256 quorum_) {
        if (owner_ == address(0)) revert ZeroAddress();
        if (quorum_ == 0) revert BadQuorum();
        owner = owner_;
        quorum = quorum_;
        isAttestor[owner_] = true;
        attestorCount = 1;
        emit AttestorSet(owner_, true);
        emit QuorumSet(quorum_);
    }

    // --- soulbound: no transfer market, ever ---
    function transfer(address, uint256) external pure returns (bool) {
        revert Soulbound();
    }
    function transferFrom(address, address, uint256) external pure returns (bool) {
        revert Soulbound();
    }
    function approve(address, uint256) external pure returns (bool) {
        revert Soulbound();
    }

    function setAttestor(address a, bool enabled) external {
        if (msg.sender != owner) revert NotOwner();
        if (a == address(0)) revert ZeroAddress();
        if (isAttestor[a] != enabled) {
            isAttestor[a] = enabled;
            attestorCount = enabled ? attestorCount + 1 : attestorCount - 1;
            emit AttestorSet(a, enabled);
        }
    }

    function setQuorum(uint256 q) external {
        if (msg.sender != owner) revert NotOwner();
        if (q == 0 || q > attestorCount) revert BadQuorum();
        quorum = q;
        emit QuorumSet(q);
    }

    /// Decay: 1% of stored balance per 30 days idle, floor 10% retained.
    /// Witness fades if you stop showing up; it never fully erases.
    function balanceOf(address a) public view returns (uint256) {
        uint256 bal = _stored[a];
        if (bal == 0) return 0;
        uint256 idleDays = (block.timestamp - lastCheckpoint[a]) / 1 days;
        uint256 decayPct = idleDays / 30; // 1% per month
        if (decayPct > 90) decayPct = 90;
        return bal * (100 - decayPct) / 100;
    }

    function tierOf(address a) external view returns (string memory) {
        uint256 b = balanceOf(a);
        if (b >= 8000) return "Diamond";
        if (b >= 6000) return "Platinum";
        if (b >= 4000) return "Gold";
        if (b >= 2000) return "Silver";
        if (b > 0) return "Bronze";
        return "Unwitnessed";
    }

    function _checkpoint(address a) internal {
        uint256 eff = balanceOf(a);
        totalSupply = totalSupply - _stored[a] + eff;
        _stored[a] = eff;
        lastCheckpoint[a] = block.timestamp;
    }

    /// Attestors vouch for evidenceHash (wave41 journal hash / registry
    /// heartbeat / task result). At quorum, mint executes exactly once.
    function attestMint(address beneficiary, uint256 amount, bytes32 evidence)
        external returns (bool minted)
    {
        if (!isAttestor[msg.sender]) revert NotAttestor();
        if (beneficiary == address(0)) revert ZeroAddress();
        if (amount == 0 || amount > CAP) revert BadAmount();
        if (evidenceUsed[evidence]) revert Replay();
        if (attested[evidence][msg.sender]) revert AlreadyAttested();
        attested[evidence][msg.sender] = true;
        uint256 votes = ++attestationCount[evidence];
        emit Attested(evidence, msg.sender, beneficiary, amount, votes);
        if (votes < quorum) return false;
        evidenceUsed[evidence] = true;
        _checkpoint(beneficiary);
        uint256 room = CAP - _stored[beneficiary];
        uint256 mintAmt = amount > room ? room : amount;
        _stored[beneficiary] += mintAmt;
        totalSupply += mintAmt;
        lastEvidence[beneficiary] = evidence;
        emit Minted(beneficiary, mintAmt, evidence, _stored[beneficiary]);
        return true;
    }

    /// Revoke for abuse: owner only, reason hash anchored (journal).
    function revoke(address a, uint256 amount, bytes32 reasonHash) external {
        if (msg.sender != owner) revert NotOwner();
        _checkpoint(a);
        uint256 burn = amount > _stored[a] ? _stored[a] : amount;
        _stored[a] -= burn;
        totalSupply -= burn;
        emit Revoked(a, burn, reasonHash);
    }
}
