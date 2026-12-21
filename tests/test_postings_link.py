"""``plan`` links postings to the applications a later Gmail sweep added (``tracker.postings.link_postings``)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tracker.postings import link_postings  # noqa: E402


def posting(pid, company, role, seen="2026-11-02", **kw):
    x = {"id": pid, "_col": "postings-2026", "company": company, "company_key": company.lower(), "role": role,
         "seen_date": seen, "tracker_id": None, "decision": None}
    x.update(kw)
    return x


def role(rid, company, title, applied):
    return {"id": rid, "company": company, "company_key": company.lower(), "role": title, "role_known": True,
            "applied": applied}


class LinkPostings(unittest.TestCase):
    roles = [
        role("acme-20261105-1", "Acme", "Operations Executive", "2026-11-05"),
        role("acme-20261001-1", "Acme", "Programme Coordinator", "2026-10-01"),
        role("brightlane-20261104-1", "Brightlane", "Student Services Executive", "2026-11-04"),
    ]

    def test_a_certain_match_is_linked_and_marked_applied(self):
        writes, report = link_postings([posting("acme-20261102-1", "Acme", "Operations Executive")], self.roles, "2026-11-06")
        self.assertEqual(len(writes), 1)
        d = writes[0]["data"]
        self.assertEqual((d["tracker_id"], d["decision"], d["decision_date"]), ("acme-20261105-1", "apply", "2026-11-05"))
        self.assertNotIn("_col", d)
        self.assertEqual(writes[0]["collection"], "postings-2026")
        self.assertTrue(report[0].startswith("LINK"))

    def test_an_application_before_the_posting_was_seen_is_not_linked(self):
        writes, _ = link_postings([posting("acme-20261102-2", "Acme", "Programme Coordinator")], self.roles, "2026-11-06")
        self.assertEqual(writes, [])

    def test_a_similar_title_is_a_question_not_a_link(self):
        writes, report = link_postings(
            [posting("brightlane-20261102-1", "Brightlane", "Student Services Officer")], self.roles, "2026-11-06"
        )
        self.assertEqual(writes, [])
        self.assertTrue(report and all(x.startswith("ASK") for x in report), report)

    def test_linked_or_decided_postings_are_left_alone(self):
        ps = [
            posting("acme-20261102-3", "Acme", "Operations Executive", tracker_id="acme-20261105-1", decision="apply"),
            posting("acme-20261102-4", "Acme", "Operations Executive", decision="skip"),
        ]
        self.assertEqual(link_postings(ps, self.roles, "2026-11-06"), ([], []))


if __name__ == "__main__":
    unittest.main()
