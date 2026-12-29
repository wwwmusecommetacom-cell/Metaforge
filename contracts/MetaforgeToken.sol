// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title MetaforgeToken — wave 39 TESTNET token
/// @notice Self-contained ERC-20 (pattern reimplemented; references:
/// hardhat-token-remix MIT MyToken, Hardhat docs). Fixed capped supply
/// minted once at construction to the owner. NO mint function after
/// launch, no pause, no blacklist, no owner drain. Testnet only:
/// this token has no value and is not for sale. God first.
contract MetaforgeToken {
    string public constant name = "Metaforge Testnet";
    string public constant symbol = "MFTC";
    uint8 public constant decimals = 18;
    uint256 public immutable cap;
    uint256 public totalSupply;
    address public immutable owner;
    bool public constant testnetOnly = true;

    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    event Transfer(address indexed from, address indexed to, uint256 value);
    event Approval(address indexed owner, address indexed spender, uint256 value);

    error ZeroAddress();
    error InsufficientBalance();
    error InsufficientAllowance();

    /// @param owner_ Doug's address (config placeholder at deploy time)
    /// @param cap_ hard cap; entire supply minted to owner_ here, once
    constructor(address owner_, uint256 cap_) {
        if (owner_ == address(0)) revert ZeroAddress();
        owner = owner_;
        cap = cap_;
        totalSupply = cap_;
        balanceOf[owner_] = cap_;
        emit Transfer(address(0), owner_, cap_);
    }

    function transfer(address to, uint256 value) external returns (bool) {
        _move(msg.sender, to, value);
        return true;
    }

    function approve(address spender, uint256 value) external returns (bool) {
        if (spender == address(0)) revert ZeroAddress();
        allowance[msg.sender][spender] = value;
        emit Approval(msg.sender, spender, value);
        return true;
    }

    function transferFrom(address from, address to, uint256 value)
        external returns (bool)
    {
        uint256 allowed = allowance[from][msg.sender];
        if (allowed != type(uint256).max) {
            if (allowed < value) revert InsufficientAllowance();
            allowance[from][msg.sender] = allowed - value;
        }
        _move(from, to, value);
        return true;
    }

    /// @notice Burn own tokens; supply only ever decreases.
    function burn(uint256 value) external {
        if (balanceOf[msg.sender] < value) revert InsufficientBalance();
        balanceOf[msg.sender] -= value;
        totalSupply -= value;
        emit Transfer(msg.sender, address(0), value);
    }

    function _move(address from, address to, uint256 value) internal {
        if (to == address(0)) revert ZeroAddress();
        if (balanceOf[from] < value) revert InsufficientBalance();
        balanceOf[from] -= value;
        balanceOf[to] += value;
        emit Transfer(from, to, value);
    }
}
