import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from cycle_engine import CycleEngine


class TestCycleEngine(unittest.TestCase):
    def test_blocks_trigger_cycles_at_interval(self):
        engine = CycleEngine(interval_blocks=100, generations=8)
        cycles = engine.simulate_blocks(start_block=1000, count=350)
        self.assertEqual([c["block_number"] for c in cycles],
                         [1000, 1100, 1200, 1300])

    def test_only_improvements_become_incumbent(self):
        engine = CycleEngine(interval_blocks=10, generations=8)
        cycles = engine.simulate_blocks(start_block=0, count=35)
        fitnesses = [c["held_out_fitness"] for c in cycles]
        self.assertEqual(engine.incumbent_fitness, max(fitnesses))
        for c in cycles:
            self.assertEqual(len(c["result_hash"]), 64)
            self.assertEqual(c["conscience_verdict"], "proceed")


if __name__ == "__main__":
    unittest.main()
