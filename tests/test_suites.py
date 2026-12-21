"""Run each script-style suite (``tests/suite_*.py``) under unittest, so one command covers everything.

The suites print one PASS/FAIL line per check and exit non-zero on any failure; they were written that way so an
assistant could run them one at a time and read the output. This wrapper keeps that format and gives CI a standard
entry point: ``python -m unittest discover -s tests``.
"""

import glob
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


class ScriptSuites(unittest.TestCase):
    def test_suites(self):
        env = dict(os.environ, PYTHONPATH=ROOT)
        for path in sorted(glob.glob(os.path.join(HERE, "suite_*.py"))):
            with self.subTest(suite=os.path.basename(path)):
                p = subprocess.run(
                    [sys.executable, path], capture_output=True, text=True, env=env, cwd=ROOT, timeout=600
                )
                failed = [line for line in p.stdout.splitlines() if line.startswith("FAIL")]
                self.assertEqual(p.returncode, 0, "\n".join(failed) or p.stdout[-2000:] + p.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
