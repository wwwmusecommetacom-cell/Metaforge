const { expect } = require("chai");
const { ethers } = require("hardhat");
const { time } = require("@nomicfoundation/hardhat-network-helpers");

describe("Wave44 Bitcoin testnet4 HTLC + WrappedTBTC", function () {
  let owner, user, v1, v2, token, htlc, wtbtc;
  const secret = ethers.encodeBytes32String("metaforge-secret");
  const hashlock = ethers.sha256(secret);
  beforeEach(async function () {
    [owner, user, v1, v2] = await ethers.getSigners();
    token = await (await ethers.getContractFactory("MetaforgeToken"))
      .deploy(owner.address, ethers.parseEther("1000000"));
    htlc = await (await ethers.getContractFactory("MetaforgeHTLC"))
      .deploy(owner.address, await token.getAddress());
    wtbtc = await (await ethers.getContractFactory("WrappedTBTC"))
      .deploy(owner.address, [v1.address, v2.address], 2, 3);
    await token.transfer(user.address, ethers.parseEther("100"));
  });

  it("HTLC claim with secret before timelock; wrong secret + replay rejected", async function () {
    const amt = ethers.parseEther("10");
    const timelock = (await time.latest()) + 3600;
    await token.connect(user).approve(await htlc.getAddress(), amt);
    const txid = ethers.keccak256(ethers.toUtf8Bytes("testnet4-txid-1"));
    await expect(htlc.connect(user).lock(owner.address, amt, hashlock, timelock, txid))
      .to.emit(htlc, "SwapLocked");
    await expect(htlc.claim(1, ethers.encodeBytes32String("wrong")))
      .to.be.revertedWithCustomError(htlc, "BadSecret");
    const before = await token.balanceOf(owner.address);
    await expect(htlc.claim(1, secret)).to.emit(htlc, "SwapClaimed").withArgs(1, secret);
    expect(await token.balanceOf(owner.address)).to.equal(before + amt);
    await expect(htlc.claim(1, secret)).to.be.revertedWithCustomError(htlc, "Done");
    await expect(htlc.refund(1)).to.be.revertedWithCustomError(htlc, "Done");
  });

  it("HTLC refund after timelock; early refund + late claim rejected", async function () {
    const amt = ethers.parseEther("5");
    const timelock = (await time.latest()) + 3600;
    await token.connect(user).approve(await htlc.getAddress(), amt);
    await htlc.connect(user).lock(owner.address, amt, hashlock, timelock, ethers.ZeroHash);
    await expect(htlc.refund(1)).to.be.revertedWithCustomError(htlc, "TooEarly");
    await time.increaseTo(timelock + 1);
    await expect(htlc.claim(1, secret)).to.be.revertedWithCustomError(htlc, "TooLate");
    const before = await token.balanceOf(user.address);
    await expect(htlc.refund(1)).to.emit(htlc, "SwapRefunded");
    expect(await token.balanceOf(user.address)).to.equal(before + amt);
  });

  it("WrappedTBTC mint needs quorum + >=3 confirmations; txid replay rejected", async function () {
    const sats = 500000n; // 0.005 tBTC faucet drip
    const txid = ethers.keccak256(ethers.toUtf8Bytes("testnet4-lock-tx"));
    async function sigs(conf) {
      const inner = ethers.keccak256(ethers.AbiCoder.defaultAbiCoder().encode(
        ["bytes32","bytes32","address","uint256","uint256","uint256"],
        [ethers.keccak256(ethers.toUtf8Bytes("METAFORGE_TBTC_MINT_V1")),
         txid, user.address, sats, conf, 31337]));
      return [await v1.signMessage(ethers.getBytes(inner)),
              await v2.signMessage(ethers.getBytes(inner))];
    }
    await expect(wtbtc.mintWithAttestation(user.address, sats, txid, 2, await sigs(2)))
      .to.be.revertedWithCustomError(wtbtc, "NotEnoughConfirmations");
    await expect(wtbtc.mintWithAttestation(user.address, sats, txid, 3, await sigs(3)))
      .to.emit(wtbtc, "Minted").withArgs(user.address, sats, txid, 3);
    expect(await wtbtc.balanceOf(user.address)).to.equal(sats);
    await expect(wtbtc.mintWithAttestation(user.address, sats, txid, 3, await sigs(3)))
      .to.be.revertedWithCustomError(wtbtc, "TxidReplay");
    await expect(wtbtc.connect(user).burn(sats, "tb1qw508d6qejxtdg4y5r3zarvary0c5xw7kxpjzsx"))
      .to.emit(wtbtc, "Burned");
    expect(await wtbtc.totalSupply()).to.equal(0);
  });
});
