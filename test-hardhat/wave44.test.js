const { expect } = require("chai");
const { ethers } = require("hardhat");

// Wave 44 bridge: lock -> attest -> mint -> burn -> attest -> unlock.
// Local chain 31337 stands in for Monad/dest; chain ids in messages
// are the real testnet ids (10143 source, 80002 dest).
const SRC = 10143, DST = 80002;
const MINT = ethers.keccak256(ethers.toUtf8Bytes("METAFORGE_BRIDGE_MINT_V1"));
const UNLOCK = ethers.keccak256(ethers.toUtf8Bytes("METAFORGE_BRIDGE_UNLOCK_V1"));

async function signAll(validators, domain, src, dst, nonce, recipient, amount) {
  const inner = ethers.keccak256(ethers.AbiCoder.defaultAbiCoder().encode(
    ["bytes32","uint256","uint256","uint256","address","uint256"],
    [domain, src, dst, nonce, recipient, amount]));
  const sigs = [];
  for (const v of validators) sigs.push(await v.signMessage(ethers.getBytes(inner)));
  return sigs;
}

describe("Wave44 MetaforgeBridge (testnet lock/mint)", function () {
  let owner, user, v1, v2, v3, token, lock, wrapped;
  const CAP = ethers.parseEther("1000000");
  beforeEach(async function () {
    [owner, user, v1, v2, v3] = await ethers.getSigners();
    token = await (await ethers.getContractFactory("MetaforgeToken")).deploy(owner.address, CAP);
    const vals = [v1.address, v2.address, v3.address];
    lock = await (await ethers.getContractFactory("MetaforgeBridgeLock"))
      .deploy(owner.address, await token.getAddress(), vals, 2);
    wrapped = await (await ethers.getContractFactory("WrappedMFTC"))
      .deploy(owner.address, CAP, vals, 2);
    await lock.setChainAllowed(DST, true);
    await wrapped.setChainAllowed(SRC, true);
    await wrapped.setChainAllowed(31337, true); // local dest chain id for mint digest
    await lock.setChainAllowed(31337, true);
    await token.transfer(user.address, ethers.parseEther("1000"));
  });

  it("lock escrows MFTC and emits nonce/recipient/amount/destChain", async function () {
    await token.connect(user).approve(await lock.getAddress(), ethers.parseEther("100"));
    await expect(lock.connect(user).lock(ethers.parseEther("100"), user.address, DST))
      .to.emit(lock, "Locked").withArgs(user.address, user.address, ethers.parseEther("100"), DST, 1);
    expect(await token.balanceOf(await lock.getAddress())).to.equal(ethers.parseEther("100"));
    expect(await lock.lockedTotal()).to.equal(ethers.parseEther("100"));
  });

  it("mint with 2-of-3 attestation; 1 signature rejected", async function () {
    const amt = ethers.parseEther("100");
    const one = await signAll([v1], MINT, SRC, 31337, 1, user.address, amt);
    await expect(wrapped.mintWithAttestation(user.address, amt, SRC, 1, one))
      .to.be.revertedWithCustomError(wrapped, "BadQuorum");
    const two = await signAll([v1, v2], MINT, SRC, 31337, 1, user.address, amt);
    await expect(wrapped.mintWithAttestation(user.address, amt, SRC, 1, two))
      .to.emit(wrapped, "Minted").withArgs(user.address, amt, SRC, 1);
    expect(await wrapped.balanceOf(user.address)).to.equal(amt);
  });

  it("replay of same (sourceChain, nonce) rejected", async function () {
    const amt = ethers.parseEther("10");
    const sigs = await signAll([v1, v2], MINT, SRC, 31337, 7, user.address, amt);
    await wrapped.mintWithAttestation(user.address, amt, SRC, 7, sigs);
    await expect(wrapped.mintWithAttestation(user.address, amt, SRC, 7, sigs))
      .to.be.revertedWithCustomError(wrapped, "Replay");
  });

  it("wrong source chain rejected; duplicate signer does not count twice", async function () {
    const amt = ethers.parseEther("10");
    const sigs = await signAll([v1, v2], MINT, 999, 31337, 1, user.address, amt);
    await expect(wrapped.mintWithAttestation(user.address, amt, 999, 1, sigs))
      .to.be.revertedWithCustomError(wrapped, "ChainNotAllowed");
    const dup = await signAll([v1, v1], MINT, SRC, 31337, 2, user.address, amt);
    await expect(wrapped.mintWithAttestation(user.address, amt, SRC, 2, dup))
      .to.be.revertedWithCustomError(wrapped, "BadQuorum");
  });

  it("burn wrapped then unlock original with quorum; full round trip", async function () {
    const amt = ethers.parseEther("50");
    await token.connect(user).approve(await lock.getAddress(), amt);
    await lock.connect(user).lock(amt, user.address, DST);
    const mintSigs = await signAll([v1, v3], MINT, SRC, 31337, 1, user.address, amt);
    await wrapped.mintWithAttestation(user.address, amt, SRC, 1, mintSigs);
    await expect(wrapped.connect(user).burn(amt, user.address, SRC))
      .to.emit(wrapped, "Burned").withArgs(user.address, user.address, amt, SRC, 1);
    const before = await token.balanceOf(user.address);
    const unlockSigs = await signAll([v2, v3], UNLOCK, DST, 31337, 1, user.address, amt);
    await lock.setChainAllowed(DST, true);
    await expect(lock.unlock(user.address, amt, DST, 1, unlockSigs))
      .to.emit(lock, "Unlocked").withArgs(user.address, amt, DST, 1);
    expect(await token.balanceOf(user.address)).to.equal(before + amt);
    expect(await lock.lockedTotal()).to.equal(0);
    await expect(lock.unlock(user.address, amt, DST, 1, unlockSigs))
      .to.be.revertedWithCustomError(lock, "Replay");
  });

  it("pause blocks lock/mint/burn; only owner pauses", async function () {
    await expect(lock.connect(user).setPaused(true))
      .to.be.revertedWithCustomError(lock, "NotOwner");
    await lock.setPaused(true); await wrapped.setPaused(true);
    await token.connect(user).approve(await lock.getAddress(), 1);
    await expect(lock.connect(user).lock(1, user.address, DST))
      .to.be.revertedWithCustomError(lock, "IsPaused");
    const sigs = await signAll([v1, v2], MINT, SRC, 31337, 1, user.address, 1);
    await expect(wrapped.mintWithAttestation(user.address, 1, SRC, 1, sigs))
      .to.be.revertedWithCustomError(wrapped, "IsPaused");
    await expect(wrapped.connect(user).burn(1, user.address, SRC))
      .to.be.revertedWithCustomError(wrapped, "IsPaused");
  });

  it("lock to unallowed dest chain rejected; zero amount rejected", async function () {
    await token.connect(user).approve(await lock.getAddress(), 10);
    await expect(lock.connect(user).lock(10, user.address, 1))
      .to.be.revertedWithCustomError(lock, "ChainNotAllowed");
    await expect(lock.connect(user).lock(0, user.address, DST))
      .to.be.revertedWithCustomError(lock, "ZeroAmount");
  });
});
