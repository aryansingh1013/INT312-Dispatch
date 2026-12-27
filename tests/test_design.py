import json
import random
import unittest

from design import explain
from discovery import INTERESTS, score
from pipeline import DATA, RULES


class ExplainTests(unittest.TestCase):
    def test_explain(self):
        """The visible reasons must always add up to the real score."""
        rows = json.loads((DATA / "hadoop.json").read_text(encoding="utf8"))
        rng = random.Random(312)
        pick = lambda n: {r["id"]: r for r in rng.sample(rows, rng.randint(0, n))}
        for _ in range(200):
            opened, saved = pick(9), pick(6)
            votes = {k: (r["category"], rng.choice([1, -1])) for k, r in pick(8).items()}
            interests = rng.sample(sorted(RULES) + INTERESTS, 3)
            for r in rng.sample(rows, 15) + list(opened.values()):
                total, parts = explain(r, interests, opened, saved, votes)
                self.assertEqual(total, sum(points for _, points in parts))
                self.assertEqual(total, score(r, interests, opened, saved, votes))
