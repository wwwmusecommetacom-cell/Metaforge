import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import google_cloud_integrations as gc

class TestGoogleCloud(unittest.TestCase):
    def test_fleet_allocate_release_exhaust(self):
        fleet = gc.FleetAllocator(replicas=2)
        a, b = fleet.allocate("t1"), fleet.allocate("t2")
        self.assertIsNotNone(a); self.assertIsNotNone(b)
        self.assertIsNone(fleet.allocate("t3"))  # honest exhaustion
        self.assertTrue(fleet.release(a))
        self.assertIsNotNone(fleet.allocate("t3"))
    def test_report_honest_about_decommission(self):
        report = gc.capability_report()
        self.assertIn("decommissioned",
                      report["blockchain_node_engine"]["service_status"])
