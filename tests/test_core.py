"""Storage, profile and dashboard: the pieces added for the git-backed, multi-owner version."""

import contextlib
import csv
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from helpers import TODAY, make_data  # noqa: E402

import tracker  # noqa: E402
from tracker import config, dashboard, store  # noqa: E402


class Store(unittest.TestCase):
    def test_canonical_write_is_byte_stable(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.json")
            store.write_json(p, {"b": 1, "a": "é"})
            first = open(p, "rb").read()
            store.write_json(p, {"a": "é", "b": 1})
            self.assertEqual(open(p, "rb").read(), first)
            self.assertTrue(first.endswith(b"\n"))
            self.assertIn("é".encode(), first)

    def test_content_hash_covers_records_not_reports(self):
        with tempfile.TemporaryDirectory() as d:
            make_data(d)
            h = store.content_hash(d)
            os.makedirs(os.path.join(d, "reports"))
            open(os.path.join(d, "reports", "tracker.md"), "w").write("generated")
            self.assertEqual(store.content_hash(d), h)
            store.write_json(os.path.join(d, "roles-2026", "acme-20261001-1.json"), {"changed": True})
            self.assertNotEqual(store.content_hash(d), h)


class Profile(unittest.TestCase):
    def tearDown(self):
        config.activate()

    def test_unknown_setting_is_an_error(self):
        with tempfile.TemporaryDirectory() as d:
            make_data(d, {"ownr": "typo"})
            with self.assertRaises(SystemExit):
                config.load_profile(d)

    def test_aliases_and_suffixes_come_from_the_profile(self):
        self.assertEqual(tracker.company_key_of("Kestrel Pte Ltd"), "kestrel")
        config.activate({"aliases": {"kestrel": "orbitly"}, "company_suffixes": ["singapore"]})
        self.assertEqual(tracker.company_key_of("Kestrel Singapore Pte Ltd"), "orbitly")
        config.activate()
        self.assertEqual(tracker.company_key_of("Kestrel Singapore"), "kestrel-singapore")

    def test_priority_groups_first_match_wins(self):
        config.activate({"priority_groups": [{"group": "A", "tracks": ["sales"]}, {"group": "B", "title": "analyst"}]})
        self.assertEqual(config.priority_group("sales", "Data Analyst"), "A")
        self.assertEqual(config.priority_group("operations", "Data Analyst"), "B")
        self.assertEqual(config.priority_group("operations", "Engineer"), "outside")
        config.activate()
        self.assertEqual(config.priority_group("sales", "x"), "")

    def test_time_zone_sets_today(self):
        config.activate({"utc_offset_hours": -8})
        self.assertEqual(config.tz().utcoffset(None).total_seconds(), -8 * 3600)


class Dashboard(unittest.TestCase):
    def setUp(self):
        config.activate()

    def view(self, d):
        rows, meta = store.load(d)
        v = tracker.View(rows, meta, TODAY)
        v.leads, v.postings, v.data_hash = [], [], store.content_hash(d)
        return v

    def test_payload_counts(self):
        with tempfile.TemporaryDirectory() as d:
            make_data(d)
            p = dashboard.payload(self.view(d))
            self.assertEqual(p["headline"]["applications"], 2)
            self.assertEqual(sum(x["n"] for x in p["phases"]), 2)
            self.assertEqual([m["month"] for m in p["months"]], ["2026-09", "2026-10"])

    def test_markup_in_data_cannot_break_out_of_the_script(self):
        with tempfile.TemporaryDirectory() as d:
            make_data(d)
            f = os.path.join(d, "roles-2026", "acme-20261001-1.json")
            r = json.load(open(f))
            r["company"] = "</script><img src=x onerror=alert(1)>"
            json.dump(r, open(f, "w"))
            html = dashboard.build(self.view(d))
            self.assertEqual(html.count("</script>"), 1)
            self.assertNotIn("innerHTML", html)


if __name__ == "__main__":
    unittest.main()


class LeadCheck(unittest.TestCase):
    """Regression: a short company key matched any employer whose name starts with it, so a related employer the
    owner listed as separate (one key is the start of the other) came back as the same company."""

    def tearDown(self):
        config.activate()

    def test_related_employer_sharing_a_prefix_is_not_the_same_company(self):
        with tempfile.TemporaryDirectory() as d:
            make_data(d)
            out = os.path.join(d, "rows.csv")
            with contextlib.redirect_stdout(io.StringIO()):
                tracker.main(["build", d, "--csv", out, "--today", TODAY])
            with open(out, encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
        row = dict(rows[0], company="Kestrel Foundation", company_key="kestrel-foundation", role="Programme Officer")
        config.activate({"related": {"kestrel": ["kestrel-foundation"], "kestrel-foundation": ["kestrel"]}})
        verdict, reasons, _ = tracker.lead_check([row], "Kestrel", "Data Analyst", TODAY)
        self.assertEqual(verdict, "new", reasons)
        self.assertTrue(any("related employer" in x for x in reasons), reasons)
        config.activate()  # with no related list the prefix still finds the earlier application, as before
        verdict, reasons, _ = tracker.lead_check([row], "Kestrel", "Data Analyst", TODAY)
        self.assertEqual(verdict, "caution", reasons)

    def check(self, sent_to, asked, title="Data Analyst", role="Programme Officer"):
        row = {"company": sent_to, "company_key": tracker.company_key_of(sent_to), "role": role, "role_known": "True",
               "applied": "2026-11-20", "status_asof": "alive_new", "stage": "no_reply", "outcome_date": "",
               "matured": "False", "any_reply": "False"}
        return tracker.lead_check([row], asked, title, TODAY)[0]

    def test_an_unlisted_name_that_extends_a_listed_employer_still_finds_it(self):
        """The fix above went too far: "Kestrel Labs", a name nobody listed, no longer found the application sent to
        "Kestrel" once the owner had listed Kestrel as related to another employer, and the answer was "new"."""
        config.activate({"related": {"kestrel": ["kestrel-foundation"]}})
        self.assertEqual(self.check("Kestrel", "Kestrel Labs"), "caution")
        self.assertEqual(self.check("Kestrel", "Kestrel Labs", title="Programme Officer"), "skip")

    def test_a_pair_listed_from_one_side_only_is_still_two_employers(self):
        config.activate({"related": {"kestrel": ["kestrel-foundation"]}})
        self.assertEqual(self.check("Kestrel Foundation", "Kestrel"), "new")
        self.assertEqual(self.check("Kestrel", "Kestrel Foundation"), "new")

    def test_two_titles_in_another_script_are_compared_as_written(self):
        """Regression: a title with no Latin letters was reduced to nothing, so any two of them were "the same job"."""
        self.assertEqual(self.check("Kestrel", "Kestrel", title="翻译", role="会计"), "caution")
        self.assertEqual(self.check("Kestrel", "Kestrel", title="翻译", role="翻译"), "skip")
        self.assertEqual(tracker.title_match("翻译", "会计"), "maybe")


class StalenessApply(unittest.TestCase):
    """Regression: staleness printed its over-firing WARNING and then applied the tags anyway."""

    def test_a_warning_stops_apply_unless_forced(self):
        from unittest import mock

        from tracker import staleness

        with tempfile.TemporaryDirectory() as d:
            make_data(d)
            log = os.path.join(d, "meta", "staleness-log.json")
            with mock.patch.object(staleness, "sanity", return_value="9 of 10 postings tagged"):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    rc = tracker.main(["staleness", d, "--apply", "yes", "--today", TODAY])
                self.assertEqual(rc, 1, out.getvalue())
                self.assertIn("NOT APPLIED", out.getvalue())
                self.assertFalse(os.path.exists(log))
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    rc = tracker.main(["staleness", d, "--apply", "yes", "--force", "yes", "--today", TODAY])
                self.assertEqual(rc, 0, out.getvalue())
                self.assertTrue(os.path.exists(log))
