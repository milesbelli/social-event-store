import calendar
import datetime
import unittest

import twitter


def grid_for(year, month):
    days = calendar.monthrange(year, month)[1]
    return twitter.calendar_grid(datetime.date(year, month, 1), tweets=[{"count": 1}] * days)


class CalendarGridTest(unittest.TestCase):
    def test_number_of_rows(self):
        for year, month, rows in ((2021, 2, 4), (2020, 2, 5), (2020, 8, 6), (2026, 12, 5)):
            with self.subTest(year=year, month=month):
                self.assertEqual(len(grid_for(year, month)), rows)

    def test_days_match_the_calendar(self):
        # monthcalendar() also starts weeks on Monday, and has 0 for the days of other months
        for year in range(2018, 2030):
            for month in range(1, 13):
                with self.subTest(year=year, month=month):
                    expected = [[str(day or "") for day in week] for week in calendar.monthcalendar(year, month)]
                    self.assertEqual([[day["day"] for day in week] for week in grid_for(year, month)], expected)


if __name__ == '__main__':
    unittest.main()
