import unittest
from datetime import date, timedelta

from club.dates import JalaliDate, gregorian_to_jalali, is_jalali_leap, jalali_to_gregorian


class DateTests(unittest.TestCase):
    def test_known_dates(self):
        self.assertEqual(gregorian_to_jalali(2026, 3, 21), (1405, 1, 1))
        self.assertEqual(jalali_to_gregorian(1405, 1, 1), (2026, 3, 21))
        self.assertEqual(gregorian_to_jalali(2026, 12, 25), (1405, 10, 4))

    def test_round_trip(self):
        current = date(2024, 1, 1)
        end = date(2027, 12, 31)
        while current <= end:
            jy, jm, jd = gregorian_to_jalali(current.year, current.month, current.day)
            self.assertEqual(
                jalali_to_gregorian(jy, jm, jd),
                (current.year, current.month, current.day),
            )
            self.assertEqual(JalaliDate(jy, jm, jd).to_gregorian(), current)
            current += timedelta(days=1)

    def test_arithmetic(self):
        start = JalaliDate(1405, 10, 4)
        self.assertEqual(start.add_days(1), JalaliDate(1405, 10, 5))
        self.assertEqual(start.add_months(1), JalaliDate(1405, 11, 4))
        self.assertEqual(start.add_months(3), JalaliDate(1406, 1, 4))
        self.assertEqual(JalaliDate(1405, 6, 31).add_months(1), JalaliDate(1405, 7, 30))
        self.assertEqual(JalaliDate.parse("1405-10-04"), start)
        self.assertEqual(str(start), "1405-10-04")

    def test_leap_and_validation(self):
        self.assertTrue(is_jalali_leap(1403))
        with self.assertRaises(ValueError):
            JalaliDate(1405, 13, 1)
        with self.assertRaises(ValueError):
            JalaliDate.parse("1405/10/04")


if __name__ == "__main__":
    unittest.main()
