import unittest
import wave47_regtest_tbtc as w

class TestWave47(unittest.TestCase):
    def test_max_mature_lock(self):
        s = w.simulate_max_lock()
        self.assertEqual(s["blocks_mined"], 101)
        self.assertEqual(s["mined_btc"], 5050)
        self.assertEqual(s["spendable_btc"], 50)
        self.assertEqual(s["locked_sats"], 5_000_000_000)
    def test_confirmations_meet_contract(self):
        self.assertGreaterEqual(w.simulate_max_lock()["confirmations"], 3)
    def test_txid_deterministic_and_unique_amount(self):
        a = w.simulate_max_lock()["simulated_lock_txid"]
        self.assertEqual(a, w.simulate_max_lock()["simulated_lock_txid"])
        self.assertNotEqual(a, w.simulate_max_lock(102)["simulated_lock_txid"])
        self.assertEqual(len(a), 64)
    def test_honest_labels(self):
        s = w.simulate_max_lock()
        self.assertIn("simulated", s["mode"])
        self.assertIn("not Doug's Base $TBTC", s["honest"])
        self.assertFalse(s["gates"]["auto_deploy"])
    def test_dest_testnets_pending(self):
        for name in ("polygonAmoy", "baseSepolia", "sepolia"):
            self.assertIsNone(w.DEST_TESTNETS[name]["wrappedTBTC"])
            self.assertTrue(w.DEST_TESTNETS[name]["faucet"].startswith("https://"))
        self.assertEqual(w.DEST_TESTNETS["monadTestnet"]["wrappedTBTC"],
                         w.WRAPPED_TBTC_MONAD)
    def test_no_mainnet_chains(self):
        for d in w.DEST_TESTNETS.values():
            self.assertIn(d["chainId"], (10143, 80002, 84532, 11155111))

if __name__ == "__main__":
    unittest.main()
