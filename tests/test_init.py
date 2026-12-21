"""``tracker init``: a stranger starts from nothing and the first check and report build pass.

Why: before ``init`` the setup guide pointed at a data folder that nothing created. These tests build that folder the
three ways a person or agent would (all options, answers typed at the prompts, defaults only), then run the real
commands on it, and make sure ``init`` can never overwrite an existing owner's folder.
"""

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tracker import config, init as tinit  # noqa: E402


def cli(*args):
    r = subprocess.run([sys.executable, "-m", "tracker", *args], cwd=ROOT, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


class Init(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = os.path.join(self.tmp.name, "data")

    def tearDown(self):
        self.tmp.cleanup()
        config.activate()

    def profile(self):
        with open(os.path.join(self.data, "meta", "profile.json"), encoding="utf-8") as f:
            return json.load(f)

    def test_options_only_then_check_and_build_pass(self):
        rc, out = cli("init", self.data, "--yes", "--owner", "Sam Lee", "--tz", "-5", "--label", "Jobs",
                      "--assistant", "Codex", "--tracks", "ops=Operations,it=IT support", "--repo", "sam/job-data")
        self.assertEqual(rc, 0, out)
        p = self.profile()
        self.assertEqual(p["utc_offset_hours"], -5)
        self.assertEqual(p["tracks"], {"ops": "Operations", "it": "IT support"})
        self.assertEqual(p["data_repo"], "sam/job-data")
        self.assertNotIn("region", p)
        rc, out = cli("check", self.data)
        self.assertEqual(rc, 0, out)
        self.assertIn("0 errors", out)
        rc, out = cli("build", self.data, "--reports")
        self.assertEqual(rc, 0, out)
        self.assertTrue(os.path.isfile(os.path.join(self.data, "reports", "dashboard.html")))

    def test_answers_typed_at_the_prompts(self):
        typed = "Ana Souza\nsg\n\nVagas\nGemini\n\n\n"  # empty time zone: take the region's
        with contextlib.redirect_stdout(io.StringIO()), unittest.mock.patch("builtins.input", side_effect=typed.split("\n")):
            p = tinit.init(self.data, {}, interactive=True)
        self.assertEqual(p["region"], "sg")
        self.assertEqual(p["utc_offset_hours"], 8)
        self.assertEqual(p["gmail_label"], "Vagas")
        self.assertNotIn("tracks", p)

    def test_defaults_are_neutral(self):
        p = tinit.init(self.data, {"yes": True}, interactive=False)
        self.assertEqual(p["utc_offset_hours"], 0)
        self.assertNotIn("region", p)

    def test_never_overwrites_an_owner_folder(self):
        tinit.init(self.data, {"owner": "First"}, interactive=False)
        with self.assertRaises(SystemExit) as e:
            tinit.init(self.data, {"owner": "Second"}, interactive=False)
        self.assertIn("already has meta/profile.json", str(e.exception))
        self.assertEqual(self.profile()["owner"], "First")

    def test_bad_answers_are_refused_before_anything_is_written(self):
        for opt in ({"region": "atlantis"}, {"tz": "eight"}, {"tracks": "Ops Team=Ops"}, {"repo": "not a repo"}):
            with self.assertRaises(SystemExit):
                tinit.init(self.data, opt, interactive=False)
            self.assertFalse(os.path.exists(os.path.join(self.data, "meta", "profile.json")), opt)


if __name__ == "__main__":
    unittest.main()
