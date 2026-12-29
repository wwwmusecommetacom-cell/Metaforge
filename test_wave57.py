import unittest
from wave57_cousins_browser import Lease,click_needs_approval,handle,GATES
class T(unittest.TestCase):
    def test_lease_takeover_invalidates(self):
        l=Lease();self.assertRaises(RuntimeError,l.ticket);l.handback();g=l.ticket();l.takeover()
        self.assertRaises(RuntimeError,lambda:l.check(g));self.assertEqual(l.status(),"HUMAN_ACTIVE")
    def test_risky(self):
        self.assertTrue(click_needs_approval({"tag":"button","label":"Next"}))
        self.assertTrue(click_needs_approval({"tag":"a","label":"Delete","href":"https://x/1"}))
        self.assertFalse(click_needs_approval({"tag":"a","label":"Docs","href":"https://x/docs"}))
    def test_handle_gates(self):
        h=handle("run wave57");self.assertEqual(h["kind"],"cousins_browser");self.assertFalse(any(GATES.values()))
if __name__=="__main__":unittest.main()
