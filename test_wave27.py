import unittest
from wave27_openminion_adapter import *
class T(unittest.TestCase):
    def test_version(self): self.assertEqual(SDK_VERSION,"0.1.27")
    def test_license(self): self.assertEqual(LICENSE,"Apache-2.0")
    def test_guardrails(self): self.assertFalse(AUTO_SEND); self.assertFalse(AUTO_DEPLOY)
    def test_tool_policy(self): self.assertFalse(tool_policy()["policy_bypassed"])
    def test_session_isolated(self): self.assertTrue(session_policy()["isolated"])
    def test_session_stable(self): self.assertFalse(session_policy("team")["isolated"])
    def test_approval_no_auto(self):
        g=ApprovalGate(); self.assertFalse(g.register("t","x")["auto_approved"])
        self.assertEqual(g.decide("t","no")["decision"],"no")
    def test_approval_unknown(self):
        with self.assertRaises(KeyError): ApprovalGate().decide("x","yes")
    def test_echo_honest(self): self.assertFalse(run_echo()["echo_is_model_proof"])
    def test_benchmark(self): self.assertEqual(benchmark()["policy_recall"],1.0)
if __name__=="__main__": unittest.main()
