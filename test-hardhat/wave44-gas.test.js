const { expect } = require("chai");
const { ethers } = require("hardhat");

const SRC = 10143;
const GAS = ethers.keccak256(ethers.toUtf8Bytes("METAFORGE_GAS_EXCHANGE_V1"));
async function signAll(validators, src, dst, nonce, recipient, amount) {
  const inner = ethers.keccak256(ethers.AbiCoder.defaultAbiCoder().encode(
    ["bytes32","uint256","uint256","uint256","address","uint256"],
    [GAS, src, dst, nonce, recipient, amount]));
  const sigs = [];
  for (const v of validators) sigs.push(await v.signMessage(ethers.getBytes(inner)));
  return sigs;
}

describe("Wave44 GasExchange (testnet, redistributes only)", function () {
  let owner, user, v1, v2, vault;
  const DAILY = ethers.parseEther("0.1"), MAX = ethers.parseEther("0.05"), LOW = ethers.parseEther("0.02");
  beforeEach(async function () {
    [owner, user, v1, v2] = await ethers.getSigners();
    vault = await (await ethers.getContractFactory("MetaforgeGasExchange"))
      .deploy(owner.address, [v1.address, v2.address], 2, DAILY, MAX, LOW);
    await vault.setChainAllowed(SRC, true);
    await vault.setChainAllowed(80002, true);
  });

  it("deposit surplus emits nonce; inventory seeds via receive", async function () {
    await owner.sendTransaction({ to: await vault.getAddress(), value: ethers.parseEther("1") });
    expect(await vault.inventory()).to.equal(ethers.parseEther("1"));
    await expect(vault.connect(user).depositForGas(user.address, 80002, { value: ethers.parseEther("0.01") }))
      .to.emit(vault, "GasDeposited")
      .withArgs(user.address, user.address, ethers.parseEther("0.01"), 80002, 1);
  });

  it("payout with quorum; replay rejected", async function () {
    await owner.sendTransaction({ to: await vault.getAddress(), value: ethers.parseEther("1") });
    const amt = ethers.parseEther("0.01");
    const sigs = await signAll([v1, v2], SRC, 31337, 1, user.address, amt);
    const before = await ethers.provider.getBalance(user.address);
    await expect(vault.payoutGas(user.address, amt, SRC, 1, sigs))
      .to.emit(vault, "GasPaidOut").withArgs(user.address, amt, SRC, 1);
    expect(await ethers.provider.getBalance(user.address)).to.equal(before + amt);
    await expect(vault.payoutGas(user.address, amt, SRC, 1, sigs))
      .to.be.revertedWithCustomError(vault, "Replay");
  });

  it("insufficient inventory rejected (exchange creates no gas)", async function () {
    const amt = ethers.parseEther("0.01");
    const sigs = await signAll([v1, v2], SRC, 31337, 1, user.address, amt);
    await expect(vault.payoutGas(user.address, amt, SRC, 1, sigs))
      .to.be.revertedWithCustomError(vault, "InsufficientInventory");
  });

  it("daily cap and max payout enforced (anti-farming)", async function () {
    await owner.sendTransaction({ to: await vault.getAddress(), value: ethers.parseEther("2") });
    const big = ethers.parseEther("0.06");
    const sigsBig = await signAll([v1, v2], SRC, 31337, 1, user.address, big);
    await expect(vault.payoutGas(user.address, big, SRC, 1, sigsBig))
      .to.be.revertedWithCustomError(vault, "PayoutTooLarge");
    for (let n = 1; n <= 2; n++) {
      const amt = ethers.parseEther("0.05");
      const sigs = await signAll([v1, v2], SRC, 31337, n, user.address, amt);
      await vault.payoutGas(user.address, amt, SRC, n, sigs);
    }
    const amt = ethers.parseEther("0.01");
    const sigs = await signAll([v1, v2], SRC, 31337, 3, user.address, amt);
    await expect(vault.payoutGas(user.address, amt, SRC, 3, sigs))
      .to.be.revertedWithCustomError(vault, "DailyCapExceeded");
  });

  it("low-water alert fires; pause blocks deposit/payout", async function () {
    await owner.sendTransaction({ to: await vault.getAddress(), value: ethers.parseEther("0.03") });
    const amt = ethers.parseEther("0.02");
    const sigs = await signAll([v1, v2], SRC, 31337, 1, user.address, amt);
    await expect(vault.payoutGas(user.address, amt, SRC, 1, sigs))
      .to.emit(vault, "InventoryLow");
    await vault.setPaused(true);
    await expect(vault.connect(user).depositForGas(user.address, 80002, { value: 1 }))
      .to.be.revertedWithCustomError(vault, "IsPaused");
  });
});
