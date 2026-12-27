import unittest
from demo import run_demo

class DemoTests(unittest.TestCase):
    def test_synthetic_demo(self):
        rows = run_demo()
        self.assertEqual([r["priority"] for r in rows], ["none", "review", "none"])
        self.assertTrue(all(r["allowed_action"] == "none" for r in rows))
        self.assertEqual(rows[1]["finding"], "unverified")
        self.assertEqual(rows, run_demo())
