import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import integration as ig


class TestIntegrationProxy(unittest.TestCase):
    def test_independent_modules_near_zero(self):
        result = ig.phi_proxy(ig.simulate("independent"))
        self.assertLess(result["phi_proxy_bits"], 0.02)

    def test_recurrent_workspace_more_integrated_than_independent(self):
        recurrent = ig.phi_proxy(ig.simulate("recurrent_workspace"))
        independent = ig.phi_proxy(ig.simulate("independent"))
        self.assertGreater(recurrent["phi_proxy_bits"],
                           5 * independent["phi_proxy_bits"])

    def test_identical_copies_integrated_but_undifferentiated(self):
        copies = ig.phi_proxy(ig.simulate("identical_copies"))
        recurrent = ig.phi_proxy(ig.simulate("recurrent_workspace"))
        self.assertGreater(copies["phi_proxy_bits"],
                           recurrent["phi_proxy_bits"])
        self.assertLess(copies["repertoire_entropy_bits"],
                        recurrent["repertoire_entropy_bits"])

    def test_proxy_labelled_honestly(self):
        result = ig.phi_proxy(ig.simulate("independent", steps=200))
        self.assertIn("not Tononi Phi", result["honesty_note"])


if __name__ == "__main__":
    unittest.main()
