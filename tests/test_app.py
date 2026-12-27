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

    def test_categories(self):
        rows = [dict(id=i, category=c) for i, c in enumerate(["Sports", "Science", "Science"])]
        self.assertEqual(rank(rows, "For You", [], []), rows)
        self.assertEqual(rank(rows, "For You", ["Science"], [],)[0], rows[1])
        self.assertEqual(rank(rows, "For You", [], [1]), [rows[2], rows[0], rows[1]])
        self.assertEqual(rank(rows, "Trending", [], []), [rows[1], rows[2], rows[0]])
        self.assertEqual(rank(rows, "", [], [], 2), [rows[2]])

    def test_ranking(self):
        first = self.rows[0]
        self.assertNotIn(first, rank(self.rows, "", [], [], 1))
        self.assertEqual(rank(self.rows, "For You", [], [first["id"]])[-1], first)

    @patch("pipeline.collect")
    def test_live_refresh(self, collect):
        from streamlit import cache_data
        cache_data.clear()
        self.addCleanup(cache_data.clear)
        collect.side_effect = [self.rows[:2], self.rows[:3]]
        app = AppTest.from_file(str(pipeline.DATA.parent / "app.py"), default_timeout=60).run()
        self.assertIn("Live RSS", app.caption[0].value)
        self.assertIn("2 stories", app.caption[0].value)
        next(b for b in app.button if b.label == "Refresh news").click().run()
        self.assertIn("3 stories", app.caption[0].value)
        self.assertEqual(collect.call_count, 2)

    @patch("pipeline.collect", return_value=[])
    def test_offline(self, mock):
        app = AppTest.from_file(str(pipeline.DATA.parent / "app.py"), default_timeout=60).run()
        self.assertIn("Offline archive", app.caption[0].value)
        app.selectbox(key="mode").set_value("Original Hadoop snapshot").run()
        self.assertIn("138 stories", app.caption[0].value)
        app.radio[0].set_value("Analytics").run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.get("plotly_chart")), 7)
        app.radio[0].set_value("Latest").run()
        app.selectbox(key="mode").set_value("Live RSS news").run()
        self.assertIn("Offline archive", app.caption[0].value)
        self.assertFalse(app.exception)
        self.assertTrue(app.button)
        for page in ("For You", "Trending", "Analytics", "About"):
            app.radio[0].set_value(page).run()
            self.assertFalse(app.exception)
