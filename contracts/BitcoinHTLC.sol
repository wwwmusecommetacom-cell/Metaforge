// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "./MetaforgeBridge.sol";

/// @title BitcoinHTLC — wave 44 Bitcoin TESTNET4 leg (BIP94)
/// @notice HTLC atomic swap between MFTC (EVM testnet) and tBTC on
/// Bitcoin testnet4. Same SHA-256 hashlock both sides:
///  BTC side (P2WSH script, documented in WAVE44_REPORT.md):
///    OP_IF OP_SHA256 <hashlock> OP_EQUALVERIFY <claimer> OP_CHECKSIG
///    OP_ELSE <locktime> OP_CHECKLOCKTIMEVERIFY OP_DROP <refunder>
///    OP_CHECKSIG OP_ENDIF
///  EVM side: this contract. Reveal secret -> claim; timelock -> refund.
/// WrappedTBTC accounting: mint only with validator attestation of a
/// testnet4 lock txid at >= requiredConfirmations (relayer verifies
/// via mempool.space/testnet4 or own node; txid replay-protected).
/// Testnet4 only: magic 0x1c163f28, P2P 48333, RPC 48332, tb1
/// addresses. No mainnet BTC, no real funds, keys never in repo.
/// God first.
contract MetaforgeHTLC {
    struct Swap {
        address sender; address recipient; uint256 amount;
        bytes32 hashlock; uint256 timelock; bool claimed; bool refunded;
        bytes32 btcTxid; // testnet4 lock txid this swap pairs with
    }
    IERC20 public immutable token;
    address public owner; bool public paused;
    uint256 public swapCounter;
    mapping(uint256 => Swap) public swaps;

    event SwapLocked(uint256 indexed id, address indexed sender,
        address indexed recipient, uint256 amount, bytes32 hashlock,
        uint256 timelock, bytes32 btcTxid);
    event SwapClaimed(uint256 indexed id, bytes32 secret);
    event SwapRefunded(uint256 indexed id);
    error NotOwner(); error IsPaused(); error ZeroAmount(); error ZeroAddress();
    error BadSecret(); error TooEarly(); error TooLate(); error Done();
    error TransferFailed(); error BadTimelock();

    constructor(address owner_, address token_) {
        uint256 id = block.chainid;
        if (!(id == 10143 || id == 80002 || id == 84532 || id == 11155111 || id == 31337))
            revert("not testnet");
        if (owner_ == address(0) || token_ == address(0)) revert ZeroAddress();
        owner = owner_; token = IERC20(token_);
    }
    function setPaused(bool p) external {
        if (msg.sender != owner) revert NotOwner(); paused = p;
    }
    function lock(address recipient, uint256 amount, bytes32 hashlock,
        uint256 timelock, bytes32 btcTxid) external returns (uint256 id)
    {
        if (paused) revert IsPaused();
        if (amount == 0) revert ZeroAmount();
        if (recipient == address(0)) revert ZeroAddress();
        if (timelock <= block.timestamp) revert BadTimelock();
        id = ++swapCounter;
        swaps[id] = Swap(msg.sender, recipient, amount, hashlock, timelock,
            false, false, btcTxid);
        if (!token.transferFrom(msg.sender, address(this), amount))
            revert TransferFailed();
        emit SwapLocked(id, msg.sender, recipient, amount, hashlock, timelock, btcTxid);
    }
    /// @notice Claim with secret; sha256(secret) must equal hashlock
    /// (same hash the Bitcoin HTLC script checks).
    function claim(uint256 id, bytes32 secret) external {
        Swap storage s = swaps[id];
        if (s.claimed || s.refunded) revert Done();
        if (block.timestamp >= s.timelock) revert TooLate();
        if (sha256(abi.encodePacked(secret)) != s.hashlock) revert BadSecret();
        s.claimed = true;
        if (!token.transfer(s.recipient, s.amount)) revert TransferFailed();
        emit SwapClaimed(id, secret); // secret now public: claim BTC side
    }
    function refund(uint256 id) external {
        Swap storage s = swaps[id];
        if (s.claimed || s.refunded) revert Done();
        if (block.timestamp < s.timelock) revert TooEarly();
        s.refunded = true;
        if (!token.transfer(s.sender, s.amount)) revert TransferFailed();
        emit SwapRefunded(id);
    }
}

/// @notice Wrapped testnet BTC accounting (8 decimals, sats).
/// Mint requires quorum attestation over (txid, recipient, sats,
/// confirmations >= required). Burn emits release request; relayer
/// pays tBTC from testnet4 inventory (redistributes, creates none).
contract WrappedTBTC is Attested {
    string public constant name = "Wrapped Bitcoin Testnet4";
    string public constant symbol = "wtBTC";
    uint8 public constant decimals = 8;
    uint256 public totalSupply;
    uint256 public requiredConfirmations;
    uint256 public burnNonceCounter;
    bool public constant testnetOnly = true;
    bytes32 public constant DOMAIN_TBTC = keccak256("METAFORGE_TBTC_MINT_V1");
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;
    mapping(bytes32 => bool) public txidProcessed;

    event Transfer(address indexed from, address indexed to, uint256 value);
    event Approval(address indexed owner, address indexed spender, uint256 value);
    event Minted(address indexed recipient, uint256 sats, bytes32 indexed btcTxid,
        uint256 confirmations);
    event Burned(address indexed sender, uint256 sats, string btcRecipient,
        uint256 nonce);
    error InsufficientBalance(); error InsufficientAllowance();
    error NotEnoughConfirmations(); error TxidReplay();

    constructor(address owner_, address[] memory validators_, uint256 quorum_,
        uint256 requiredConfirmations_)
        Attested(owner_, validators_, quorum_)
    { requiredConfirmations = requiredConfirmations_; }

    function setRequiredConfirmations(uint256 n) external onlyOwner {
        requiredConfirmations = n;
    }
    /// @notice Attestation digest binds txid+recipient+sats+confirmations.
    function tbtcDigest(bytes32 btcTxid, address recipient, uint256 sats,
        uint256 confirmations) public view returns (bytes32)
    {
        bytes32 inner = keccak256(abi.encode(DOMAIN_TBTC, btcTxid, recipient,
            sats, confirmations, block.chainid));
        return keccak256(abi.encodePacked("\x19Ethereum Signed Message:\n32", inner));
    }
    function mintWithAttestation(address recipient, uint256 sats, bytes32 btcTxid,
        uint256 confirmations, bytes[] calldata sigs) external notPaused
    {
        if (sats == 0) revert ZeroAmount();
        if (recipient == address(0)) revert ZeroAddress();
        if (confirmations < requiredConfirmations) revert NotEnoughConfirmations();
        if (txidProcessed[btcTxid]) revert TxidReplay();
        txidProcessed[btcTxid] = true;
        _verifyQuorum(tbtcDigest(btcTxid, recipient, sats, confirmations), sigs);
        totalSupply += sats; balanceOf[recipient] += sats;
        emit Transfer(address(0), recipient, sats);
        emit Minted(recipient, sats, btcTxid, confirmations);
    }
    function burn(uint256 sats, string calldata btcRecipient)
        external notPaused returns (uint256 nonce)
    {
        if (sats == 0) revert ZeroAmount();
        if (balanceOf[msg.sender] < sats) revert InsufficientBalance();
        balanceOf[msg.sender] -= sats; totalSupply -= sats;
        nonce = ++burnNonceCounter;
        emit Transfer(msg.sender, address(0), sats);
        emit Burned(msg.sender, sats, btcRecipient, nonce);
    }
    function transfer(address to, uint256 value) external returns (bool) {
        if (to == address(0)) revert ZeroAddress();
        if (balanceOf[msg.sender] < value) revert InsufficientBalance();
        balanceOf[msg.sender] -= value; balanceOf[to] += value;
        emit Transfer(msg.sender, to, value); return true;
    }
    function approve(address spender, uint256 value) external returns (bool) {
        if (spender == address(0)) revert ZeroAddress();
        allowance[msg.sender][spender] = value;
        emit Approval(msg.sender, spender, value); return true;
    }
    function transferFrom(address from, address to, uint256 value) external returns (bool) {
        uint256 allowed = allowance[from][msg.sender];
        if (allowed != type(uint256).max) {
            if (allowed < value) revert InsufficientAllowance();
            allowance[from][msg.sender] = allowed - value;
        }
        if (to == address(0)) revert ZeroAddress();
        if (balanceOf[from] < value) revert InsufficientBalance();
        balanceOf[from] -= value; balanceOf[to] += value;
        emit Transfer(from, to, value); return true;
    }
}
