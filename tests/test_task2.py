import json
import unittest
from unittest.mock import patch
from collections import Counter
import streamlit as st
from streamlit.testing.v1 import AppTest

from discovery import countries, groups, score
from pipeline import DATA


class TaskTwo(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads((DATA/"hadoop.json").read_text(encoding="utf8"))

    def test_hive(self):
        totals = {"category": {}, "source": {}}
        for line in (DATA/"hive.tsv").read_text().splitlines():
            field, label, n = line.split("\t")
            totals[field][label] = int(n)
        for field in totals:
            self.assertEqual(totals[field], Counter(r[field] for r in self.rows))

    def test_scores(self):
        row = self.rows[0]
        category = row["category"]
        self.assertEqual(score(row,[category],{}, {}, {}), 5)
        self.assertEqual(score(row,[],{row["id"]:row},{},{}), -3)
        self.assertEqual(score(row,[],{},{"saved":row},{"vote":(category,1)}), 7)
        self.assertEqual(score(row,[],{},{},{"vote":(category,-1)}), -3)

    def test_locations_and_groups(self):
        row = dict(self.rows[0], title="Two countries discuss trade in Delhi",description="")
        self.assertIn("India", countries(row))
        other = dict(row,source="Another publisher",id="other")
        self.assertEqual(groups([row,other])[row["id"]],[other])
        self.assertFalse(groups([row,dict(other,source=row["source"])]))

    @patch("pipeline.collect")
    def test_profiles_and_views(self, collect):
        st.cache_data.clear()
        self.addCleanup(st.cache_data.clear)
        collect.return_value = self.rows
        app = AppTest.from_file(str(DATA.parent/"app.py"),default_timeout=40).run()
        next(b for b in app.button if b.label=="Save").click().run()
        self.assertEqual(len(app.session_state["profiles"]["Reader"]["saved"]),1)
        for section in ["Saved","Perspectives","India","Globe","For You","Profile"]:
            app.radio[0].set_value(section).run()
            self.assertFalse(app.exception)
        app.text_input[0].set_value("Second")
        next(b for b in app.button if b.label=="Create profile").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["active"],"Second")
        self.assertFalse(app.session_state["profiles"]["Second"]["saved"])
        app.toggle[0].set_value(True).run()
        app.selectbox[0].set_value("Latest YARN run").run()
        self.assertFalse(app.exception)
        self.assertIn("YARN",app.caption[0].value)
