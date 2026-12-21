"""Region presets (tracker.regions): the code is neutral, and one profile setting switches a country's terms on.

The checks that matter: a profile with no region sees none of Singapore's boards, schemes or words; ``"region":
"sg"`` brings every one of them back exactly as before (the real-data check compares whole report sets); an
explicit time zone beats the region's; a typo in the region is refused with the list of known ones; and a record
written for a region the profile has not switched on is refused with a message that names the fix.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tracker import config, matching, postings, regions, rules, staleness  # noqa: E402
from tracker.validate import region_hint  # noqa: E402


class Regions(unittest.TestCase):
    def tearDown(self):
        config.activate()

    def test_no_region_is_neutral(self):
        config.activate()
        self.assertEqual(config.get("utc_offset_hours"), 0)
        for sg in ("jobstreet", "mycareersfuture", "careers_gov"):
            self.assertNotIn(sg, rules.CHANNEL)
        self.assertEqual(postings.P_ENUM["scheme"], {"none", "unknown"})
        self.assertNotIn("singapore", matching.STOPW)
        self.assertNotIn("mycareersfuture.gov.sg", staleness.RULES["platform_life"])
        self.assertEqual(config.REGION["lang"], "en")

    def test_sg_brings_back_every_singapore_default(self):
        config.activate({"region": "sg"})
        self.assertEqual(config.get("utc_offset_hours"), 8)
        self.assertTrue({"jobstreet", "mycareersfuture", "careers_gov", "company_site"} <= rules.CHANNEL)
        self.assertTrue({"CCP", "CLT", "attach_and_train", "GRIT", "none"} <= postings.P_ENUM["scheme"])
        self.assertTrue({"singapore", "sg", "ccp", "clt"} <= matching.STOPW)
        self.assertEqual(staleness.RULES["platform_life"]["sg.jobstreet.com"], 30)
        self.assertEqual(staleness.RULES["platform_life"]["linkedin.com"], 180)
        self.assertEqual(config.REGION["lang"], "en-SG")
        # the same title with and without the country name is one job
        self.assertEqual(matching.title_match("Operations Analyst (Singapore)", "Operations Analyst SG"), "same")

    def test_own_time_zone_and_channels_win_or_add(self):
        config.activate({"region": "sg", "utc_offset_hours": 9, "channels": ["campus_fair"]})
        self.assertEqual(config.get("utc_offset_hours"), 9)
        self.assertIn("campus_fair", rules.CHANNEL)
        self.assertIn("jobstreet", rules.CHANNEL)

    def test_unknown_region_is_refused_with_the_known_ones(self):
        with self.assertRaises(SystemExit) as e:
            config.activate({"region": "singapore"})
        self.assertIn("'sg'", str(e.exception))

    def test_hint_names_the_region_for_its_values(self):
        self.assertIn('"region": "sg"', region_hint("jobstreet"))
        self.assertIn('"region": "sg"', region_hint("CCP"))
        self.assertEqual(region_hint("pigeon_post"), "")

    def test_switching_back_leaves_nothing_behind(self):
        config.activate({"region": "sg"})
        config.activate()
        self.assertNotIn("jobstreet", rules.CHANNEL)
        self.assertEqual(staleness._site("sg.jobstreet.com"), "sg.jobstreet.com")
        self.assertEqual(regions.merged(None)["channels"], [])


if __name__ == "__main__":
    unittest.main()
