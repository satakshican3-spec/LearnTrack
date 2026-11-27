import unittest
from datetime import date, timedelta

from study_data import build_demo, merge_backup, read_backup, summarise, to_csv, weekly_activity


class StudyHistoryTests(unittest.TestCase):
    today = date(2026, 11, 26)

    def session(self, days_ago, hours=0.5, subject="Math"):
        return {"Date": (self.today - timedelta(days=days_ago)).isoformat(), "Subject": subject, "Hours": hours}

    def test_first_session_and_level_threshold(self):
        self.assertEqual(summarise([], self.today)["level"], 1)
        result = summarise([self.session(0, 5)], self.today)
        self.assertEqual((result["total_minutes"], result["xp"], result["level"], result["streak"]), (300, 500, 2, 1))

    def test_streak_uses_consecutive_dates_not_number_of_submissions(self):
        logs = [self.session(0), self.session(0), self.session(1), self.session(3)]
        self.assertEqual(summarise(logs, self.today)["streak"], 2)
        self.assertEqual(summarise([self.session(1), self.session(2)], self.today)["streak"], 2)
        self.assertEqual(summarise([self.session(2)], self.today)["streak"], 0)

    def test_week_has_zero_filled_days_and_sums_sessions(self):
        week = weekly_activity([self.session(0), self.session(0), self.session(9)], self.today)
        self.assertEqual(len(week), 7)
        self.assertEqual([day["Minutes"] for day in week], [0, 0, 0, 0, 0, 0, 60])

    def test_backup_round_trip_preserves_duplicate_sessions(self):
        logs = [self.session(0), self.session(0), self.session(1, 1.25, "French")]
        self.assertEqual(read_backup(to_csv(logs).encode(), self.today), logs)

    def test_invalid_backups_are_rejected(self):
        invalid = [b"Subject,Hours\nMath,1", b"Date,Subject,Hours\n2026-11-27,Math,1", b"Date,Subject,Hours\n2026-11-26,Math,nan", b"Date,Subject,Hours\n2026-11-26,Math,-1", b"Date,Subject,Hours\n2026-11-26,Math,13", b"Date,Subject,Hours\n2026-11-26,<script>,1", b"Date,Subject,Hours\ninvalid,Math,1", b"Date,Subject,Hours\n2026-11-26,Math", b"\xff"]
        for data in invalid:
            with self.subTest(data=data), self.assertRaises(ValueError):
                read_backup(data, self.today)

    def test_merge_keeps_repeated_sessions_and_is_idempotent(self):
        existing = [self.session(0)]
        backup = [self.session(0), self.session(0), self.session(1)]
        additions = merge_backup(existing, backup)
        self.assertEqual(additions, [self.session(0), self.session(1)])
        self.assertEqual(merge_backup(existing + additions, backup), [])

    def test_demo_is_repeatable_and_ends_today(self):
        self.assertEqual(build_demo(self.today), build_demo(self.today))
        self.assertEqual(summarise(build_demo(self.today), self.today)["streak"], 7)


if __name__ == "__main__":
    unittest.main()
