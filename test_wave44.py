import unittest
import wave44_bridge as w

class TestWave44(unittest.TestCase):
    def test_chains_testnet_only(self):
        self.assertEqual(set(w.CHAINS), {10143, 80002, 84532, 11155111})
        self.assertTrue(w.MAINNET_IDS.isdisjoint(w.CHAINS))
    def test_status_gates(self):
        s = w.status()
        self.assertTrue(s["testnet_only"])
        self.assertFalse(s["auto_send"] or s["auto_merge"] or s["auto_deploy"] or s["network"])
        self.assertEqual(s["mftc_monad"], "0x4ca78526a702fbcad996ae8905e9fb672ce57b5c")
    def test_bridge_round_trip(self):
        b = w.simulate_bridge()
        self.assertTrue(b["conserved"] and b["replay_blocked"])
    def test_gas_caps(self):
        g = w.simulate_gas()
        self.assertEqual(g["results"], ["paid", "paid", "daily_cap"])
    def test_gas_insufficient(self):
        g = w.simulate_gas(inventory=0.0, payouts=(0.01,))
        self.assertEqual(g["results"], ["insufficient_inventory"])
    def test_faucets_present(self):
        for c in w.CHAINS.values():
            self.assertTrue(c["faucet"].startswith("https://"))
    def test_benchmark_honest_losses(self):
        self.assertTrue(w.benchmark()["losses"])

if __name__ == "__main__":
    unittest.main()

class TestWave44Bitcoin(unittest.TestCase):
    # BIP173 testnet P2WPKH example + taproot-length tb1p (checksum via validate)
    def test_tb1_valid_v0(self):
        r = w.validate_tb1("tb1qw508d6qejxtdg4y5r3zarvary0c5xw7kxpjzsx")
        self.assertTrue(r["valid"], r); self.assertEqual(r["witness_version"], 0)
    def test_bc1_mainnet_rejected(self):
        self.assertFalse(w.validate_tb1("bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4")["valid"])
    def test_tb1_bad_checksum(self):
        self.assertFalse(w.validate_tb1("tb1qw508d6qejxtdg4y5r3zarvary0c5xw7kxpjzxx")["valid"])
    def test_htlc_logic(self):
        h = w.simulate_htlc()
        self.assertEqual(h["wrong_secret"], "bad_secret")
        self.assertEqual(h["claim"], "claimed")
        self.assertEqual(h["replay"], "done")
    def test_testnet4_params(self):
        self.assertEqual(w.BTC_TESTNET4["magic"], "0x1c163f28")
        self.assertEqual(w.BTC_TESTNET4["p2p_port"], 48333)

class TestWave44Regtest(unittest.TestCase):
    def test_bcrt1_valid(self):
        # BIP173 regtest example address
        r = w.validate_bcrt1("bcrt1qw508d6qejxtdg4y5r3zarvary0c5xw7kygt080")
        self.assertTrue(r["valid"], r)
    def test_tb1_not_regtest(self):
        self.assertFalse(w.validate_bcrt1("tb1qw508d6qejxtdg4y5r3zarvary0c5xw7kxpjzsx")["valid"])
    def test_regtest_mining_maturity(self):
        s = w.simulate_regtest(blocks=101)
        self.assertEqual(s["mined_btc"], 5050); self.assertEqual(s["spendable_btc"], 50)
    def test_regtest_credit_caps_and_inventory(self):
        s = w.simulate_regtest()
        self.assertEqual(s["results"], ["paid", "paid", "daily_cap"])
        s2 = w.simulate_regtest(gas_inventory=0.03, deposits=(0.05,))
        self.assertEqual(s2["results"], ["insufficient_inventory"])
