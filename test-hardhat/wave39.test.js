const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("Wave39 MetaforgeToken (testnet)", function () {
  it("mints capped supply once to owner, no mint function", async function () {
    const [owner, alice] = await ethers.getSigners();
    const cap = ethers.parseUnits("1000000", 18);
    const T = await ethers.getContractFactory("MetaforgeToken");
    const t = await T.deploy(owner.address, cap);
    expect(await t.totalSupply()).to.equal(cap);
    expect(await t.balanceOf(owner.address)).to.equal(cap);
    expect(await t.cap()).to.equal(cap);
    expect(t.mint).to.equal(undefined);
    await t.transfer(alice.address, 100n);
    expect(await t.balanceOf(alice.address)).to.equal(100n);
    await expect(t.connect(alice).transfer(owner.address, 101n))
      .to.be.revertedWithCustomError(t, "InsufficientBalance");
    await t.approve(alice.address, 50n);
    await t.connect(alice).transferFrom(owner.address, alice.address, 50n);
    expect(await t.balanceOf(alice.address)).to.equal(150n);
    await t.connect(alice).burn(50n);
    expect(await t.totalSupply()).to.equal(cap - 50n);
  });
});

describe("Wave39 MetaforgeEscrow (testnet)", function () {
  it("arbiter approves release to beneficiary, one-shot", async function () {
    const [depositor, arbiter, beneficiary] = await ethers.getSigners();
    const E = await ethers.getContractFactory("MetaforgeEscrow");
    const e = await E.deploy(arbiter.address, beneficiary.address,
      { value: ethers.parseEther("0.01") });
    await expect(e.connect(depositor).approve())
      .to.be.revertedWithCustomError(e, "NotArbiter");
    const before = await ethers.provider.getBalance(beneficiary.address);
    await e.connect(arbiter).approve();
    const after = await ethers.provider.getBalance(beneficiary.address);
    expect(after - before).to.equal(ethers.parseEther("0.01"));
    await expect(e.connect(arbiter).approve())
      .to.be.revertedWithCustomError(e, "AlreadySettled");
  });

  it("arbiter refunds depositor", async function () {
    const [depositor, arbiter, beneficiary] = await ethers.getSigners();
    const E = await ethers.getContractFactory("MetaforgeEscrow");
    const e = await E.deploy(arbiter.address, beneficiary.address,
      { value: ethers.parseEther("0.01") });
    await e.connect(arbiter).refund();
    expect(await ethers.provider.getBalance(await e.getAddress()))
      .to.equal(0n);
    expect(await e.settled()).to.equal(true);
    expect(await e.approved()).to.equal(false);
  });
});
