"""``plan`` links postings to the applications a later Gmail sweep added (``tracker.postings.link_postings``)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tracker.postings import link_postings  # noqa: E402
from tracker.validate import validate_postings  # noqa: E402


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


class OnlyCertainLinks(unittest.TestCase):
    """Regression: a posting was linked to the application of a different job at the same company, because titles that
    are only alike counted as the same. The link also recorded that the owner had applied to it."""

    def plan(self, postings, roles):
        writes, report = link_postings(postings, roles, "2026-11-06")
        return {w["doc_id"]: w["data"]["tracker_id"] for w in writes}, [x[:4].strip() for x in report]

    def test_titles_that_differ_in_one_telling_word_are_a_question(self):
        for seen, applied in (
            ("Cloud Platform Support Engineer", "Cloud Platform Support Analyst"),  # another job
            ("Platform Operations Lead", "Platform Operations Specialist"),  # another level
            ("Platform Specialist (Payments)", "Platform Specialist"),  # one team of perhaps several
            ("Platform Specialist II", "Platform Specialist"),
        ):
            with self.subTest(seen=seen):
                p, r = posting("acme-20261102-1", "Acme", seen), role("acme-20261105-1", "Acme", applied, "2026-11-05")
                self.assertEqual(self.plan([p], [r]), ({}, ["ASK"]))

    def test_spelling_order_and_contract_terms_may_differ(self):
        for seen, applied in (
            ("Programmes Coordinator", "Programme Coordinator (1-Year Contract)"),
            ("Platform Ops Specialist (Payments)", "Platform Operations Specialist, Payments"),
            ("Data Analyst (Hybrid)", "Data Analyst"),
        ):
            with self.subTest(seen=seen):
                p, r = posting("acme-20261102-1", "Acme", seen), role("acme-20261105-1", "Acme", applied, "2026-11-05")
                self.assertEqual(self.plan([p], [r])[0], {"acme-20261102-1": "acme-20261105-1"})

    def test_the_exact_title_wins_over_a_close_one(self):
        roles = [role("acme-20261105-1", "Acme", "Platform Specialist", "2026-11-05"),
                 role("acme-20261105-2", "Acme", "Platform Specialist (Payments)", "2026-11-05")]
        got, _ = self.plan([posting("acme-20261102-1", "Acme", "Platform Specialist (Payments)")], roles)
        self.assertEqual(got, {"acme-20261102-1": "acme-20261105-2"})

    def test_one_application_answers_one_posting(self):
        r = role("acme-20261105-1", "Acme", "Data Analyst", "2026-11-05")
        a, b = posting("acme-20261102-1", "Acme", "Data Analyst"), posting("acme-20261103-1", "Acme", "Data Analyst")
        self.assertEqual(self.plan([a, b], [r]), ({}, ["ASK", "ASK"]))
        a.update(tracker_id="acme-20261105-1", decision="apply")
        self.assertEqual(self.plan([a, b], [r]), ({}, ["ASK"]))

    def test_the_same_title_sent_much_later_is_a_question(self):
        p, r = posting("acme-20260901-1", "Acme", "Data Analyst", seen="2026-09-01"), role("acme-20261105-1", "Acme", "Data Analyst", "2026-11-05")
        self.assertEqual(self.plan([p], [r]), ({}, ["ASK"]))

    def test_an_application_already_accounted_for_raises_no_question_on_a_similar_title(self):
        r = role("acme-20261105-1", "Acme", "Platform Analyst, Payments", "2026-11-05")
        a = posting("acme-20261102-1", "Acme", "Platform Analyst, Payments")
        b = posting("acme-20261102-2", "Acme", "Platform Engineer, Payments")
        self.assertEqual(self.plan([b, a], [r]), ({"acme-20261102-1": "acme-20261105-1"}, ["LINK"]))

    def test_the_same_requisition_id_links_whatever_the_title(self):
        p = posting("acme-20261102-1", "Acme", "Analyst, Data and Insights", req_id="R-100")
        r = dict(role("acme-20261105-1", "Acme", "Data Analyst", "2026-11-05"), req_id="R-100")
        self.assertEqual(self.plan([p], [r])[0], {"acme-20261102-1": "acme-20261105-1"})

    def test_an_answer_stops_the_question(self):
        r = role("acme-20261105-1", "Acme", "Platform Analyst", "2026-11-05")
        p = posting("acme-20261102-1", "Acme", "Platform Engineer")
        self.assertEqual(self.plan([p], [r]), ({}, ["ASK"]))
        self.assertEqual(self.plan([dict(p, distinct_from=["acme-20261105-1"])], [r]), ({}, []))
        self.assertEqual(self.plan([dict(p, _call={"s": "not_fit", "d": "2026-11-05"})], [r]), ({}, []))

    def test_distinct_from_must_name_another_real_application(self):
        r = role("acme-20261105-1", "Acme", "Platform Analyst", "2026-11-05")
        p = posting("acme-20261102-1", "Acme", "Platform Engineer", tracker_id="acme-20261105-1")
        found = lambda ids: [m for _, _, m in validate_postings([dict(p, distinct_from=ids)], [r], "2026-11-06") if "distinct_from" in m]  # noqa: E731
        self.assertEqual(len(found(["acme-20260101-9"])), 1)
        self.assertEqual(len(found(["acme-20261105-1"])), 1)
        self.assertEqual(found([]), [])


if __name__ == "__main__":
    unittest.main()
