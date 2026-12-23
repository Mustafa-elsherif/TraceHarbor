import unittest, json
from bellbudget.agent import DATA, BASE, GRID, audit, evaluate, propose


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads(DATA.read_text())

    def test_reference(self):
        self.assertEqual(
            evaluate(self.rows, BASE),
            dict(streams=17, hits=14, windows=17, pages=203, outside=174),
        )
        self.assertEqual(len(set(GRID)), 256)

    def test_abstain(self):
        self.assertIsNone(propose(self.rows, 0))
        with self.assertRaises(ValueError):
            audit(self.rows, -2)

    def test_unseen_label_isolation(self):
        pair = self.rows[:2]
        before = audit(pair, 12)["actions"][0]["policy"]
        pair[0]["events"] = []
        self.assertEqual(before, audit(pair, 12)["actions"][0]["policy"])
