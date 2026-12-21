// SPDX-License-Identifier: Apache-2.0
pragma solidity ^0.8.24;

/// @title MetaForgeCycle — block-triggered self-enhancement registry
/// @notice Doug's idea (2026-12-20): each new block can trigger a
/// self-enhancement cycle. Honest architecture: the heavy computation
/// (evolution, workspace, conscience) runs off-chain; this contract is
/// the public heartbeat and record. It emits CycleDue when enough
/// blocks have passed, and stores the hash + measured fitness of each
/// completed cycle. It holds no funds and cannot move anyone's assets.
/// Deploy to a testnet (Sepolia) first; mainnet/L2 only by Doug's
/// explicit decision, with his wallet.
contract MetaForgeCycle {
    address public immutable keeper;      // off-chain cycle runner
    uint256 public immutable cycleIntervalBlocks;
    uint256 public lastCycleBlock;
    uint256 public cycleCount;
    bytes32 public lastResultHash;
    uint256 public lastFitnessMilli;      // held-out fitness * 1000

    event CycleDue(uint256 indexed cycle, uint256 blockNumber);
    event CycleRecorded(
        uint256 indexed cycle,
        uint256 blockNumber,
        bytes32 resultHash,
        uint256 fitnessMilli,
        bool improved
    );

    error NotKeeper();
    error TooSoon(uint256 blocksRemaining);

    constructor(address keeper_, uint256 cycleIntervalBlocks_) {
        keeper = keeper_;
        cycleIntervalBlocks = cycleIntervalBlocks_;
        lastCycleBlock = block.number;
    }

    /// @notice Chainlink-Automation-style check: is a cycle due?
    function checkUpkeep(bytes calldata)
        external
        view
        returns (bool upkeepNeeded, bytes memory performData)
    {
        upkeepNeeded = block.number >= lastCycleBlock + cycleIntervalBlocks;
        performData = abi.encode(cycleCount + 1);
    }

    /// @notice Keeper calls this when due; emits the trigger event the
    /// off-chain MetaForge listener watches for.
    function performUpkeep(bytes calldata) external {
        if (msg.sender != keeper) revert NotKeeper();
        uint256 dueAt = lastCycleBlock + cycleIntervalBlocks;
        if (block.number < dueAt) revert TooSoon(dueAt - block.number);
        emit CycleDue(cycleCount + 1, block.number);
    }

    /// @notice Record a completed off-chain cycle. Only verified,
    /// measured results belong here; the hash anchors the full report.
    function recordCycle(bytes32 resultHash, uint256 fitnessMilli)
        external
    {
        if (msg.sender != keeper) revert NotKeeper();
        bool improved = fitnessMilli > lastFitnessMilli;
        cycleCount += 1;
        lastCycleBlock = block.number;
        lastResultHash = resultHash;
        if (improved) lastFitnessMilli = fitnessMilli;
        emit CycleRecorded(
            cycleCount, block.number, resultHash, fitnessMilli, improved
        );
    }
}
