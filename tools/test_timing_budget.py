import unittest
from timing_budget import budget

class TimingBudgetTests(unittest.TestCase):
    def test_120_bpm(self):
        result = budget(120)
        self.assertEqual(result["step_us"],125000)
        self.assertEqual(result["gate_us"],100000)
        self.assertEqual(result["estimated_note_events_per_second"],96)
    def test_invalid_bpm(self):
        with self.assertRaises(ValueError):
            budget(0)
if __name__ == "__main__":
    unittest.main()
