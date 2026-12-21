"""``sync begin / finish / abort`` against a real git repository with a local bare remote."""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from helpers import TODAY, make_data  # noqa: E402

import tracker  # noqa: E402
from tracker import gitops  # noqa: E402


def git(path, *a):
    return subprocess.run(["git", "-C", path, *a], capture_output=True, text=True, check=True).stdout.strip()


def run(*argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        try:
            rc = tracker.main(list(argv) + ["--today", TODAY])
        except SystemExit as e:  # refusals exit with a message
            return 1, buf.getvalue() + str(e)
    return rc, buf.getvalue()


class GitSync(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = self.tmp.name
        self.remote = os.path.join(root, "owner", "job-data.git")
        os.makedirs(self.remote)
        git(self.remote, "init", "-q", "--bare", "-b", "main")
        self.data = os.path.join(root, "clone")
        os.makedirs(self.data)
        git(self.data, "init", "-q", "-b", "main")
        git(self.data, "config", "user.email", "test@example.com")
        git(self.data, "config", "user.name", "Test")
        git(self.data, "remote", "add", "origin", self.remote)
        make_data(self.data, {"owner": "Test", "data_repo": "owner/job-data"})
        with open(os.path.join(self.data, ".gitignore"), "w") as f:
            f.write(".tracker/\ninbox/\n")
        git(self.data, "add", ".")
        git(self.data, "commit", "-qm", "seed")
        git(self.data, "push", "-q", "origin", "main")

    def tearDown(self):
        self.tmp.cleanup()

    def test_round_trip_makes_one_commit_and_pushes(self):
        rc, out = run("sync", "begin", self.data)
        self.assertEqual(rc, 0, out)
        self.assertTrue(os.path.exists(gitops.lock_path(self.data)))
        f = os.path.join(self.data, "roles-2026", "acme-20261001-1.json")
        r = json.load(open(f))
        r.update(stage="rejected", first_reply="2026-10-05", outcome_date="2026-10-05")
        r["steps"] = [{"d": "2026-10-05", "t": "rejected", "note": "Rejected by email"}]
        json.dump(r, open(f, "w"))
        rc, out = run("sync", "finish", self.data, "-m", "sync: one rejection")
        self.assertEqual(rc, 0, out)
        self.assertFalse(os.path.exists(gitops.lock_path(self.data)))
        self.assertEqual(git(self.remote, "log", "-1", "--format=%s", "main"), "sync: one rejection")
        for name in ("tracker.md", "brief.md", "applications.csv", "dashboard.html", "status.json"):
            self.assertTrue(os.path.exists(os.path.join(self.data, "reports", name)), name)
        status = json.load(open(os.path.join(self.data, "reports", "status.json")))
        self.assertEqual(status["content_hash"], tracker.store.content_hash(self.data))
        self.assertTrue(status["doctor_ok"])
        self.assertEqual(git(self.data, "status", "--porcelain"), "")

    def test_second_sync_reports_doctor_ok(self):
        """Regression: doctor ran before status.json was rewritten, so it compared the new data with the previous
        sync's hash and recorded doctor_ok false whenever a sync changed records and a status.json already existed."""
        for stage in ("first", "second"):  # two syncs that each change a record; the second finds a status.json
            run("sync", "begin", self.data)
            f = os.path.join(self.data, "roles-2026", "acme-20261001-1.json")
            r = json.load(open(f))
            r["note"] = stage + " note"
            json.dump(r, open(f, "w"))
            rc, out = run("sync", "finish", self.data, "-m", "sync: " + stage)
            self.assertEqual(rc, 0, out)
            status = json.load(open(os.path.join(self.data, "reports", "status.json")))
            self.assertTrue(status["doctor_ok"], (stage, out))
            self.assertEqual(status["content_hash"], tracker.store.content_hash(self.data))

    def test_a_run_that_changes_nothing_makes_no_commit(self):
        """Regression: a second begin/finish with nothing new committed reports/status.json alone, because the
        recount moved last_sync_at. Every sync on the second data repository came in pairs like that."""
        run("sync", "begin", self.data)
        f = os.path.join(self.data, "roles-2026", "acme-20261001-1.json")
        r = json.load(open(f))
        r["note"] = "a change"
        json.dump(r, open(f, "w"))
        self.assertEqual(run("sync", "finish", self.data, "-m", "sync: a change")[0], 0)
        head = git(self.remote, "rev-parse", "main")
        self.assertEqual(run("sync", "begin", self.data)[0], 0)
        rc, out = run("sync", "finish", self.data, "-m", "sync: again")
        self.assertEqual(rc, 0, out)
        self.assertIn("no commit", out)
        self.assertEqual(git(self.remote, "rev-parse", "main"), head)
        self.assertFalse(os.path.exists(gitops.lock_path(self.data)))

    def test_finish_rebuilds_reports_left_stale_by_a_direct_commit(self):
        """Regression: a commit that changed meta/profile.json without rebuilding reports left them stale, and the
        next finish with nothing new skipped the rebuild, so doctor kept failing."""
        run("sync", "begin", self.data)
        self.assertEqual(run("sync", "finish", self.data, "-m", "sync: first")[0], 0)
        p = os.path.join(self.data, "meta", "profile.json")
        prof = json.load(open(p)) if os.path.exists(p) else {}
        prof["assistant"] = "Someone"
        os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump(prof, open(p, "w"))
        git(self.data, "add", "-A")
        git(self.data, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "edit by hand")
        head = git(self.data, "rev-parse", "HEAD")
        run("sync", "begin", self.data)
        rc, out = run("sync", "finish", self.data, "-m", "sync: repair")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("no commit", out)
        self.assertNotEqual(git(self.data, "rev-parse", "HEAD"), head)

    def _change_a_record(self, note):
        f = os.path.join(self.data, "roles-2026", "acme-20261001-1.json")
        r = json.load(open(f))
        r["note"] = note
        json.dump(r, open(f, "w"))

    def test_a_commit_left_by_a_failed_push_is_pushed_on_the_next_finish(self):
        """Regression: when the push failed after the commit, the lock stayed, and the next finish saw nothing
        changed and ended with "no commit", so the commit never reached the data repository."""
        run("sync", "begin", self.data)
        self._change_a_record("a change")
        git(self.data, "remote", "set-url", "origin", os.path.join(self.tmp.name, "missing", "job-data.git"))
        rc, out = run("sync", "finish", self.data, "-m", "sync: a change")
        self.assertEqual(rc, 1, out)
        self.assertIn("push failed", out)
        self.assertNotIn("rejected", out)
        self.assertTrue(os.path.exists(gitops.lock_path(self.data)))
        git(self.data, "remote", "set-url", "origin", self.remote)
        rc, out = run("sync", "finish", self.data, "-m", "sync: retry")
        self.assertEqual(rc, 0, out)
        self.assertIn("pushed the earlier commit", out)
        self.assertEqual(git(self.remote, "rev-parse", "main"), git(self.data, "rev-parse", "HEAD"))
        self.assertEqual(git(self.remote, "log", "-1", "--format=%s", "main"), "sync: a change")
        self.assertFalse(os.path.exists(gitops.lock_path(self.data)))

    def test_a_push_the_repository_rejects_says_so(self):
        other = os.path.join(self.tmp.name, "other")
        git(self.tmp.name, "clone", "-q", self.remote, other)
        open(os.path.join(other, "elsewhere.txt"), "w").write("x")
        git(other, "add", ".")
        git(other, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "elsewhere")
        git(other, "push", "-q", "origin", "main")
        gitops.acquire_lock(self.data)  # a run that began before the other push
        self._change_a_record("a change")
        rc, out = run("sync", "finish", self.data, "-m", "sync: a change")
        self.assertEqual(rc, 1, out)
        self.assertIn("rejected", out)
        self.assertIn("Do not force-push", out)

    def test_issue_log_is_committed_with_the_sync(self):
        run("sync", "begin", self.data)
        os.makedirs(os.path.join(self.data, "issues"))
        open(os.path.join(self.data, "issues", "tracker-issues.md"), "w").write("## an issue\n")
        rc, out = run("sync", "finish", self.data, "-m", "sync: report an issue")
        self.assertEqual(rc, 0, out)
        self.assertIn("issues/tracker-issues.md", git(self.remote, "show", "--name-only", "--format=", "main"))

    def test_finish_refuses_files_outside_the_data_folders(self):
        run("sync", "begin", self.data)
        open(os.path.join(self.data, "notes.txt"), "w").write("x")
        rc, out = run("sync", "finish", self.data)
        self.assertEqual(rc, 1)
        self.assertIn("notes.txt", out)

    def test_finish_refuses_email_content(self):
        run("sync", "begin", self.data)
        f = os.path.join(self.data, "roles-2026", "acme-20261001-1.json")
        r = json.load(open(f))
        r["body"] = "Dear candidate..."
        json.dump(r, open(f, "w"))
        rc, out = run("sync", "finish", self.data)
        self.assertEqual(rc, 1)
        self.assertIn("email content must not be stored", out)

    def test_second_run_is_locked_out_until_abort(self):
        self.assertEqual(run("sync", "begin", self.data)[0], 0)
        rc, out = run("sync", "begin", self.data)
        self.assertEqual(rc, 1)
        self.assertIn("lock", out)
        open(os.path.join(self.data, "roles-2026", "new-20261007-1.json"), "w").write("{}")
        rc, out = run("sync", "abort", self.data)
        self.assertEqual(rc, 0, out)
        self.assertFalse(os.path.exists(os.path.join(self.data, "roles-2026", "new-20261007-1.json")))
        self.assertEqual(run("sync", "begin", self.data)[0], 0)

    def test_begin_refuses_a_remote_other_than_the_profile_data_repo(self):
        git(self.data, "remote", "set-url", "origin", "https://github.com/someone/else.git")
        rc, out = run("sync", "begin", self.data, "--no-pull")
        self.assertEqual(rc, 1)
        self.assertIn("profile's data_repo is owner/job-data", out)

    def test_begin_refuses_the_code_repository(self):
        os.makedirs(os.path.join(self.data, "tracker"))
        open(os.path.join(self.data, "tracker", "__init__.py"), "w").close()
        git(self.data, "add", ".")
        git(self.data, "commit", "-qm", "code")
        rc, out = run("sync", "begin", self.data, "--no-pull")
        self.assertEqual(rc, 1)
        self.assertIn("code repository", out)

    def test_remote_slug(self):
        self.assertEqual(gitops.remote_slug("https://github.com/Owner/Job-Data.git"), "owner/job-data")
        self.assertEqual(gitops.remote_slug("git@github.com:owner/job-data.git"), "owner/job-data")


if __name__ == "__main__":
    unittest.main()
