import json
import unittest
from unittest.mock import patch

import pipeline
from ranking import rank
from streamlit.testing.v1 import AppTest


class NewsTests(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads((pipeline.DATA/"sample.json").read_text())

    def test_clean(self):
        self.assertEqual(pipeline.clean("<b>Space</b> &amp; time"), "Space & time")
        self.assertEqual(list(pipeline.unique(self.rows*2)), self.rows)

    def test_ranking(self):
        first = self.rows[0]
        self.assertNotIn(first, rank(self.rows, "", [], [], 1))
        self.assertEqual(rank(self.rows, "For You", [], [first["id"]])[-1], first)

    @patch("pipeline.collect", return_value=[])
    def test_offline(self, mock):
        app = AppTest.from_file(str(pipeline.DATA.parent / "app.py"), default_timeout=60).run()
        self.assertFalse(app.exception)
        self.assertTrue(app.button)
        for page in ("For You", "Trending", "Analytics", "About"):
            app.radio[0].set_value(page).run()
            self.assertFalse(app.exception)
