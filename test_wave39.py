import unittest
from pathlib import Path
import wave39_testnet as w
import wave31_triggers as t


class Wave39(unittest.TestCase):
    def test_testnet_only(self):
        s = w.status()
        self.assertTrue(s["testnet_only"]); self.assertFalse(s["mainnet"])
        self.assertFalse(s["for_sale"]); self.assertEqual(s["value"], "none")
    def test_networks(self):
        self.assertEqual(w.NETWORKS["sepolia"]["chain_id"], 11155111)
        self.assertEqual(w.NETWORKS["baseSepolia"]["chain_id"], 84532)
        self.assertEqual(w.NETWORKS["monadTestnet"]["chain_id"], 10143)
    def test_files_present(self):
        self.assertTrue(w.status()["all_files_present"])
    def test_no_mint_no_mainnet_in_sources(self):
        tok = Path("contracts/MetaforgeToken.sol").read_text()
        self.assertNotIn("function mint", tok)
        cfg = Path("hardhat.config.js").read_text()
        self.assertNotIn("chainId: 1,", cfg)
        self.assertIn("10143", cfg)
        dep = Path("scripts/deploy.js").read_text()
        self.assertIn("Refusing non-testnet", dep)
    def test_no_private_key_committed(self):
        for f in w.FILES + ["wave39_testnet.py"]:
            txt = Path(f).read_text()
            self.assertNotRegex(txt, r"0x[0-9a-fA-F]{64}")
    def test_trigger(self):
        self.assertTrue(t.run_trigger("wave39")["ok"])
        self.assertTrue(t.run_trigger("mempool")["ok"])
    def test_gates(self):
        self.assertFalse(w.AUTO_DEPLOY); self.assertTrue(w.GOD_FIRST)


if __name__ == "__main__":
    unittest.main()
