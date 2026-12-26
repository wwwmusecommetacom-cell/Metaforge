const {expect}=require("chai");const {ethers}=require("hardhat");
describe("ForeverHome",function(){
 it("quorum mint, soulbound, replay, revoke",async function(){
  const [owner,a2,stranger,doug]=await ethers.getSigners();
  const F=await ethers.getContractFactory("ForeverHome");
  const c=await F.deploy(owner.address,2);await c.waitForDeployment();
  await c.setAttestor(a2.address,true);
  const ev=ethers.keccak256(ethers.toUtf8Bytes("witness:fcc-9530603"));
  expect(await c.attestMint.staticCall(doug.address,100,ev)).to.equal(false);
  await c.attestMint(doug.address,100,ev);
  await c.connect(a2).attestMint(doug.address,100,ev);
  expect(await c.balanceOf(doug.address)).to.equal(100n);
  expect(await c.tierOf(doug.address)).to.equal("Bronze");
  await expect(c.connect(doug).transfer(stranger.address,1)).to.be.revertedWithCustomError(c,"Soulbound");
  await expect(c.attestMint(doug.address,100,ev)).to.be.revertedWithCustomError(c,"Replay");
  await expect(c.connect(stranger).attestMint(doug.address,10,ethers.ZeroHash)).to.be.revertedWithCustomError(c,"NotAttestor");
  await c.revoke(doug.address,100,ethers.keccak256(ethers.toUtf8Bytes("abuse")));
  expect(await c.balanceOf(doug.address)).to.equal(0n);
 });
});
