"""The agent guides: AGENTS.md (the one guide), GEMINI.md and CLAUDE.md (tool extras).

Why these checks exist. Google Antigravity loads AGENTS.md and GEMINI.md from the workspace root into every
conversation, cuts any single rule file at 24,000 bytes (counted after ``@[label](path)`` includes are expanded),
and gives all always-on rules a shared 20,000-token budget (antigravity.google/docs/rules, read 2026-12-20). When
the old GEMINI.md grew to 28.7 KB, its last sections were silently dropped, and nothing failed. These tests make
that failure loud:

* every guide file stays under 24,000 bytes;
* GEMINI.md does not include AGENTS.md (Antigravity loads it already; an include would count it twice);
* AGENTS.md and GEMINI.md together stay well inside the token budget (estimated at 3 bytes per token, which is
  pessimistic for English text, so the real count is lower);
* every section the skills, docs and data repository refer to by number still exists in AGENTS.md;
* every file the guides send the agent to exists, and no file still points to a GEMINI.md section.
"""

import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUIDES = ("AGENTS.md", "GEMINI.md", "CLAUDE.md")
BYTE_LIMIT = 24000  # Antigravity truncates a rule file past this
TOKEN_BUDGET = 20000  # shared by all always-on rules in Antigravity
SECTIONS = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "9a", "10", "11", "11a", "11b", "12")


def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read()


def expanded(name, seen=()):
    """The file as Antigravity measures it: every ``@[label](path)`` include replaced by that file's text."""
    text = read(name)
    base = os.path.dirname(name)

    def inline(m):
        target = os.path.normpath(os.path.join(base, m.group(1)))
        if target in seen:
            return ""
        return expanded(target, seen + (name,))

    return re.sub(r"@\[[^\]]*\]\(([^)]+)\)", inline, text)


class Guides(unittest.TestCase):
    def test_each_guide_fits_antigravity_file_limit(self):
        for name in GUIDES:
            size = len(expanded(name).encode("utf-8"))
            self.assertLess(size, BYTE_LIMIT, f"{name} is {size} bytes; Antigravity cuts rule files at {BYTE_LIMIT}")

    def test_gemini_does_not_include_agents(self):
        self.assertNotRegex(read("GEMINI.md"), r"@\[[^\]]*\]\([^)]*AGENTS\.md\)")

    def test_always_on_rules_fit_token_budget(self):
        total = sum(len(expanded(n).encode("utf-8")) for n in ("AGENTS.md", "GEMINI.md"))
        self.assertLess(total / 3, TOKEN_BUDGET / 2, "AGENTS.md + GEMINI.md use over half of Antigravity's rule budget")

    def test_claude_imports_agents(self):
        self.assertEqual(read("CLAUDE.md").splitlines()[0].strip(), "@AGENTS.md")

    def test_agents_points_tool_users_to_their_files(self):
        head = "\n".join(read("AGENTS.md").splitlines()[:6])
        self.assertIn("CLAUDE.md", head)
        self.assertIn("GEMINI.md", head)

    def test_numbered_sections_exist(self):
        headings = set(re.findall(r"^#{2,3} (\d+[ab]?)\. ", read("AGENTS.md"), re.M))
        for s in SECTIONS:
            self.assertIn(s, headings, f"AGENTS.md has no section {s}")

    def test_referenced_files_exist(self):
        for name in GUIDES:
            for path in re.findall(r"`((?:docs|\.agents/skills)/[\w./-]+\.md)`", read(name)):
                self.assertTrue(os.path.isfile(os.path.join(ROOT, path)), f"{name} points to missing {path}")

    def test_no_file_points_to_a_gemini_section(self):
        for folder, _, files in os.walk(ROOT):
            if any(part in folder for part in (".git", "build", "egg-info", "__pycache__")):
                continue
            for f in files:
                if f.endswith((".md", ".py")) and f != "test_guides.py":
                    with open(os.path.join(folder, f), encoding="utf-8") as fh:
                        text = fh.read()
                    self.assertNotRegex(text, r"GEMINI\.md`?,? sections? \d", os.path.join(folder, f))


if __name__ == "__main__":
    unittest.main()
