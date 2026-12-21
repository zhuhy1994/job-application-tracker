"""The recommendations ledger: keys, the incremental window, merging a pull, and refusing bad updates."""

import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tracker import config, gitops, reco  # noqa: E402
from tracker.store import load, load_postings  # noqa: E402

DEMO = os.path.join(ROOT, "demo", "data")
TODAY = "2026-12-15"


class Keys(unittest.TestCase):
    def test_tracking_parameters_do_not_change_the_key(self):
        a = reco.key("https://www.LinkedIn.com/jobs/view/123/?trk=one&refId=x")
        b = reco.key("https://www.linkedin.com/jobs/view/123?trk=two#top")
        self.assertEqual(a, b)
        self.assertEqual(a, "https://www.linkedin.com/jobs/view/123")

    def test_company_and_title_when_there_is_no_link(self):
        self.assertEqual(reco.key("see email", "Acme  Ltd", " School Ops Exec"), "acme ltd|school ops exec")
        self.assertEqual(reco.key(None, "Acme", None), "")


class Ledger(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = os.path.join(self.tmp.name, "data")
        shutil.copytree(DEMO, self.data)
        config.activate(config.load_profile(self.data))

    def tearDown(self):
        config.activate()
        self.tmp.cleanup()

    def update(self, **kw):
        path = os.path.join(self.tmp.name, "up.json")
        with open(path, "w") as f:
            json.dump(kw, f)
        return path

    def test_first_pull_reads_the_default_window(self):
        self.assertEqual(reco.pull_window(reco.empty(), TODAY, 14).isoformat(), "2026-12-01")

    def test_next_pull_starts_a_day_before_the_newest_email_in_local_time(self):
        led = dict(reco.empty(), last_email_at="2026-12-10T17:30:00Z")  # 01:30 on 11 Dec in UTC+8
        config.activate({"utc_offset_hours": 8})  # the default zone is UTC now; this test is about a UTC+8 owner
        try:
            self.assertEqual(reco.pull_window(led, TODAY, 14).isoformat(), "2026-12-10")
        finally:
            config.activate()

    def test_record_merges_and_never_moves_backwards(self):
        up = self.update(
            pulled_at="2026-12-15T02:00:00Z",
            last_email_at="2026-12-14T08:00:00Z",
            threads={"t1": 2},
            seen=[{"link": "https://example.com/job/1?src=mail", "verdict": "too_senior"}],
        )
        self.assertEqual(reco.record(self.data, up, TODAY, apply=True), 0)
        older = self.update(last_email_at="2026-12-01T00:00:00Z", threads={"t1": 3})
        self.assertEqual(reco.record(self.data, older, TODAY, apply=True), 0)
        led = reco.load(self.data)
        self.assertEqual(led["last_email_at"], "2026-12-14T08:00:00Z")
        self.assertEqual(led["threads"]["t1"]["n"], 3)
        self.assertEqual(led["seen"]["https://example.com/job/1"]["verdict"], "too_senior")
        self.assertEqual(reco.validate(led), [])

    def test_bad_update_changes_nothing(self):
        up = self.update(seen=[{"link": "https://example.com/job/2", "verdict": "maybe"}])
        self.assertEqual(reco.record(self.data, up, TODAY, apply=True), 1)
        self.assertFalse(os.path.exists(os.path.join(self.data, reco.LEDGER)))
        self.assertEqual(reco.record(self.data, self.update(last_email_at="yesterday"), TODAY, apply=True), 1)

    def test_check_finds_seen_and_already_logged_postings(self):
        rows, meta = load(self.data)
        postings = load_postings(self.data, meta)
        logged = next(p for p in postings if p.get("link"))
        reco.record(
            self.data, self.update(seen=[{"company": "Acme", "title": "Ops", "verdict": "out_of_scope"}]), TODAY, True
        )
        res = dict(reco.check(self.data, postings, [logged["link"] + "?utm=x", "Acme | Ops", "Other | Role", ""]))
        self.assertTrue(res[logged["link"] + "?utm=x"].startswith("LOGGED"))
        self.assertTrue(res["Acme | Ops"].startswith("SEEN"))
        self.assertEqual(res["Other | Role"], "NEW")

    def test_round_files_are_allowed_in_a_sync_and_other_files_are_not(self):
        ok = ["rounds/2026-12-15-1.md", "search/site-notes.md", "meta/reco-ledger.json", "issues/search-issues.md"]
        self.assertEqual(gitops.disallowed(ok), [])
        self.assertEqual(gitops.disallowed(["notes.txt"]), ["notes.txt"])


class Profile(unittest.TestCase):
    def tearDown(self):
        config.activate()

    def test_search_settings_merge_over_the_defaults(self):
        config.activate({"search": {"max_years": 3}})
        self.assertEqual(config.get("search")["max_years"], 3)
        self.assertIsNone(config.get("search")["location"])  # no place is assumed: the owner sets it

    def test_unknown_search_setting_is_refused(self):
        with self.assertRaises(SystemExit):
            config.activate({"search": {"max_yrs": 3}})


if __name__ == "__main__":
    unittest.main()
