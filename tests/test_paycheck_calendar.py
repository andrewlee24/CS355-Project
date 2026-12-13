import unittest
from datetime import date

from PaycheckCalendar import format_payday_date, parse_payday_date, scheduled_paydays


class ScheduledPaydaysTests(unittest.TestCase):
    def test_payday_date_uses_month_day_year_format(self):
        parsed_date = parse_payday_date("12-05-2026")
        self.assertEqual(parsed_date, date(2026, 12, 5))
        self.assertEqual(format_payday_date(parsed_date), "12-05-2026")

    def test_payday_date_rejects_noncanonical_formats(self):
        for value in ("2026-12-05", "1-2-2026"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_payday_date(value)

    def test_biweekly_dates_follow_the_anchor(self):
        self.assertEqual(
            scheduled_paydays(
                date(2026, 1, 2), "biweekly", date(2026, 2, 1)
            ),
            [date(2026, 2, 13), date(2026, 2, 27)],
        )

    def test_weekly_dates_repeat_through_selected_month(self):
        self.assertEqual(
            scheduled_paydays(
                date(2026, 5, 29), "weekly", date(2026, 6, 1)
            ),
            [
                date(2026, 6, 5),
                date(2026, 6, 12),
                date(2026, 6, 19),
                date(2026, 6, 26),
            ],
        )

    def test_monthly_payday_clamps_to_short_month_without_drifting(self):
        self.assertEqual(
            scheduled_paydays(
                date(2026, 1, 31), "monthly", date(2026, 2, 1)
            ),
            [date(2026, 2, 28)],
        )
        self.assertEqual(
            scheduled_paydays(
                date(2026, 1, 31), "monthly", date(2026, 3, 1)
            ),
            [date(2026, 3, 31)],
        )

    def test_monthly_schedule_has_no_payday_before_its_anchor_month(self):
        self.assertEqual(
            scheduled_paydays(
                date(2026, 1, 15), "monthly", date(2025, 12, 1)
            ),
            [],
        )


if __name__ == "__main__":
    unittest.main()
