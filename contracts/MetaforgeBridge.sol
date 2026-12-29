// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title MetaforgeBridge — wave 44 TESTNET lock/mint bridge
/// @notice Lock MFTC on Monad testnet (10143), mint WrappedMFTC on
/// Polygon Amoy (80002) / Base Sepolia (84532) / Sepolia (11155111),
/// burn wrapped to unlock. Validator-attestation quorum (wave 43
/// ledger pattern: attest before release), replay protection by
/// (sourceChain, nonce), pause, Doug owner gate. Constructor refuses
/// any chain that is not an allowlisted testnet (31337 = local
/// Hardhat). Testnet only: no value, not for sale, no mainnet.
/// God first. Mental privacy.

interface IERC20 {
    function transferFrom(address from, address to, uint256 value) external returns (bool);
    function transfer(address to, uint256 value) external returns (bool);
    function balanceOf(address account) external view returns (uint256);
}

abstract contract Attested {
    address public owner;
    bool public paused;
    uint256 public quorum;
    mapping(address => bool) public isValidator;
    address[] public validators;
    mapping(uint256 => bool) public allowedChain;
    mapping(bytes32 => bool) public processed; // replay: keccak(sourceChain, nonce)

    event Paused(bool paused);
    event ValidatorSet(address indexed validator, bool enabled);
    event QuorumSet(uint256 quorum);
    event ChainAllowed(uint256 indexed chainId, bool allowed);

    error NotOwner();
    error IsPaused();
    error ZeroAddress();
    error ZeroAmount();
    error ChainNotAllowed(uint256 chainId);
    error Replay();
    error BadQuorum();
    error NotTestnet(uint256 chainId);

    modifier onlyOwner() { if (msg.sender != owner) revert NotOwner(); _; }
    modifier notPaused() { if (paused) revert IsPaused(); _; }

    constructor(address owner_, address[] memory validators_, uint256 quorum_) {
        uint256 id = block.chainid;
        if (!(id == 10143 || id == 80002 || id == 84532 || id == 11155111 || id == 31337))
            revert NotTestnet(id);
        if (owner_ == address(0)) revert ZeroAddress();
        owner = owner_;
        for (uint256 i = 0; i < validators_.length; i++) {
            if (validators_[i] == address(0)) revert ZeroAddress();
            if (!isValidator[validators_[i]]) {
                isValidator[validators_[i]] = true;
                validators.push(validators_[i]);
            }
        }
        if (quorum_ == 0 || quorum_ > validators.length) revert BadQuorum();
        quorum = quorum_;
    }

    function setPaused(bool p) external onlyOwner { paused = p; emit Paused(p); }
    function setChainAllowed(uint256 chainId, bool ok) external onlyOwner {
        allowedChain[chainId] = ok; emit ChainAllowed(chainId, ok);
    }
    function setQuorum(uint256 q) external onlyOwner {
        if (q == 0 || q > validators.length) revert BadQuorum();
        quorum = q; emit QuorumSet(q);
    }
    function setValidator(address v, bool enabled) external onlyOwner {
        if (v == address(0)) revert ZeroAddress();
        if (enabled && !isValidator[v]) { isValidator[v] = true; validators.push(v); }
        if (!enabled) isValidator[v] = false;
        emit ValidatorSet(v, enabled);
    }
    function validatorCount() external view returns (uint256) { return validators.length; }

    /// @notice Attestation digest validators sign (eth_signMessage style).
    function attestationDigest(
        bytes32 domain, uint256 sourceChain, uint256 destChain,
        uint256 nonce, address recipient, uint256 amount
    ) public pure returns (bytes32) {
        bytes32 inner = keccak256(abi.encode(domain, sourceChain, destChain, nonce, recipient, amount));
        return keccak256(abi.encodePacked("\x19Ethereum Signed Message:\n32", inner));
    }

    function _verifyQuorum(bytes32 digest, bytes[] calldata sigs) internal view {
        if (sigs.length < quorum) revert BadQuorum();
        address[] memory seen = new address[](sigs.length);
        uint256 count = 0;
        for (uint256 i = 0; i < sigs.length; i++) {
            address signer = _recover(digest, sigs[i]);
            if (!isValidator[signer]) continue;
            bool dup = false;
            for (uint256 j = 0; j < count; j++) if (seen[j] == signer) dup = true;
            if (!dup) { seen[count++] = signer; }
        }
        if (count < quorum) revert BadQuorum();
    }

    function _recover(bytes32 digest, bytes calldata sig) internal pure returns (address) {
        if (sig.length != 65) return address(0);
        bytes32 r; bytes32 s; uint8 v;
        assembly {
            r := calldataload(sig.offset)
            s := calldataload(add(sig.offset, 32))
            v := byte(0, calldataload(add(sig.offset, 64)))
        }
        if (v < 27) v += 27;
        if (v != 27 && v != 28) return address(0);
        // reject malleable s
        if (uint256(s) > 0x7fffffffffffffffffffffffffffffff5d576e7357a4501ddfe92f46681b20a0)
            return address(0);
        return ecrecover(digest, v, r, s);
    }

    function _markProcessed(uint256 sourceChain, uint256 nonce) internal {
        bytes32 key = keccak256(abi.encode(sourceChain, nonce));
        if (processed[key]) revert Replay();
        processed[key] = true;
    }
}

/// @notice Source side: lock MFTC (Monad testnet), unlock on burn proof.
contract MetaforgeBridgeLock is Attested {
    IERC20 public immutable token;
    uint256 public nonceCounter;
    uint256 public lockedTotal;
    bytes32 public constant DOMAIN_UNLOCK = keccak256("METAFORGE_BRIDGE_UNLOCK_V1");

    event Locked(address indexed sender, address indexed recipient,
        uint256 amount, uint256 indexed destChain, uint256 nonce);
    event Unlocked(address indexed recipient, uint256 amount,
        uint256 indexed sourceChain, uint256 nonce);
    error TokenTransferFailed();

    constructor(address owner_, address token_, address[] memory validators_, uint256 quorum_)
        Attested(owner_, validators_, quorum_)
    {
        if (token_ == address(0)) revert ZeroAddress();
        token = IERC20(token_);
    }

    function lock(uint256 amount, address recipient, uint256 destChain)
        external notPaused returns (uint256 nonce)
    {
        if (amount == 0) revert ZeroAmount();
        if (recipient == address(0)) revert ZeroAddress();
        if (!allowedChain[destChain]) revert ChainNotAllowed(destChain);
        nonce = ++nonceCounter;
        lockedTotal += amount;
        if (!token.transferFrom(msg.sender, address(this), amount)) revert TokenTransferFailed();
        emit Locked(msg.sender, recipient, amount, destChain, nonce);
    }

    /// @notice Release locked MFTC after wrapped burn attested by quorum.
    function unlock(address recipient, uint256 amount, uint256 sourceChain,
        uint256 nonce, bytes[] calldata sigs) external notPaused
    {
        if (amount == 0) revert ZeroAmount();
        if (recipient == address(0)) revert ZeroAddress();
        if (!allowedChain[sourceChain]) revert ChainNotAllowed(sourceChain);
        _markProcessed(sourceChain, nonce);
        bytes32 digest = attestationDigest(DOMAIN_UNLOCK, sourceChain,
            block.chainid, nonce, recipient, amount);
        _verifyQuorum(digest, sigs);
        lockedTotal -= amount;
        if (!token.transfer(recipient, amount)) revert TokenTransferFailed();
        emit Unlocked(recipient, amount, sourceChain, nonce);
    }
}

/// @notice Destination side: WrappedMFTC minted only with quorum
/// attestation of a source lock; burn emits proof for unlock.
contract WrappedMFTC is Attested {
    string public constant name = "Wrapped Metaforge Testnet";
    string public constant symbol = "wMFTC";
    uint8 public constant decimals = 18;
    uint256 public immutable cap;
    uint256 public totalSupply;
    uint256 public burnNonceCounter;
    bool public constant testnetOnly = true;
    bytes32 public constant DOMAIN_MINT = keccak256("METAFORGE_BRIDGE_MINT_V1");

    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    event Transfer(address indexed from, address indexed to, uint256 value);
    event Approval(address indexed owner, address indexed spender, uint256 value);
    event Minted(address indexed recipient, uint256 amount,
        uint256 indexed sourceChain, uint256 nonce);
    event Burned(address indexed sender, address indexed recipient,
        uint256 amount, uint256 indexed destChain, uint256 nonce);

    error InsufficientBalance();
    error InsufficientAllowance();
    error CapExceeded();

    constructor(address owner_, uint256 cap_, address[] memory validators_, uint256 quorum_)
        Attested(owner_, validators_, quorum_)
    { cap = cap_; }

    function mintWithAttestation(address recipient, uint256 amount,
        uint256 sourceChain, uint256 nonce, bytes[] calldata sigs)
        external notPaused
    {
        if (amount == 0) revert ZeroAmount();
        if (recipient == address(0)) revert ZeroAddress();
        if (!allowedChain[sourceChain]) revert ChainNotAllowed(sourceChain);
        _markProcessed(sourceChain, nonce);
        bytes32 digest = attestationDigest(DOMAIN_MINT, sourceChain,
            block.chainid, nonce, recipient, amount);
        _verifyQuorum(digest, sigs);
        if (totalSupply + amount > cap) revert CapExceeded();
        totalSupply += amount;
        balanceOf[recipient] += amount;
        emit Transfer(address(0), recipient, amount);
        emit Minted(recipient, amount, sourceChain, nonce);
    }

    function burn(uint256 amount, address recipient, uint256 destChain)
        external notPaused returns (uint256 nonce)
    {
        if (amount == 0) revert ZeroAmount();
        if (recipient == address(0)) revert ZeroAddress();
        if (!allowedChain[destChain]) revert ChainNotAllowed(destChain);
        if (balanceOf[msg.sender] < amount) revert InsufficientBalance();
        balanceOf[msg.sender] -= amount;
        totalSupply -= amount;
        nonce = ++burnNonceCounter;
        emit Transfer(msg.sender, address(0), amount);
        emit Burned(msg.sender, recipient, amount, destChain, nonce);
    }

    function transfer(address to, uint256 value) external returns (bool) {
        _move(msg.sender, to, value); return true;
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
        _move(from, to, value); return true;
    }
    function _move(address from, address to, uint256 value) internal {
        if (to == address(0)) revert ZeroAddress();
        if (balanceOf[from] < value) revert InsufficientBalance();
        balanceOf[from] -= value; balanceOf[to] += value;
        emit Transfer(from, to, value);
    }
}
