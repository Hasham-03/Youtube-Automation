import unittest
from datetime import date, datetime, timezone

from daily_pipeline import scheduled_slot
from kids_content import STORY_BANK, _duration_seconds, select_daily_story


class KidsContentTests(unittest.TestCase):
    def test_four_slots_select_distinct_original_stories(self):
        stories = [
            select_daily_story({}, date.fromordinal(7), slot)
            for slot in range(4)
        ]

        self.assertEqual(len({story["id"] for story in stories}), 4)
        self.assertTrue(all(len(story["scenes"]) == 3 for story in stories))
        self.assertEqual(len(STORY_BANK), 28)
        self.assertTrue(all(len(", ".join(story["tags"])) <= 500 for story in stories))

    def test_trend_score_prioritizes_matching_topics(self):
        date_seed = date.fromordinal(7)
        trending_story = select_daily_story({"space": 10.0}, date_seed, 0)
        baseline_story = select_daily_story({}, date_seed, 0)

        self.assertEqual(trending_story["topic"], "space")
        self.assertNotEqual(baseline_story["topic"], "space")

    def test_short_duration_filter_accepts_three_minutes(self):
        self.assertEqual(_duration_seconds("PT2M59S"), 179)
        self.assertEqual(_duration_seconds("PT3M"), 180)
        self.assertGreater(_duration_seconds("PT3M1S"), 180)

    def test_scheduled_utc_runs_map_to_four_eastern_slots(self):
        run_times = (
            datetime(2026, 1, 15, 14, tzinfo=timezone.utc),
            datetime(2026, 1, 15, 17, tzinfo=timezone.utc),
            datetime(2026, 1, 15, 21, tzinfo=timezone.utc),
            datetime(2026, 1, 16, 1, tzinfo=timezone.utc),
        )

        self.assertEqual([scheduled_slot(run) for run in run_times], [0, 1, 2, 3])


if __name__ == "__main__":
    unittest.main()
