import unittest

from club.exceptions import ValidationError
from club.validators import (
    validate_card_number,
    validate_cvv2,
    validate_day,
    validate_email,
    validate_equipment,
    validate_exp_month,
    validate_exp_year,
    validate_password,
    validate_time,
    validate_username,
)


class ValidatorTests(unittest.TestCase):
    def test_password_rules(self):
        for value in ("Member@123", "abc1&", "A1@"):
            self.assertEqual(validate_password(value), value)
        for value in ("password", "12345678", "abcdef@", "abcdef1", "@&#"):
            with self.assertRaises(ValidationError):
                validate_password(value)

    def test_email_rules(self):
        for value in ("user@example.com", "a.b+tag@sub.domain.org"):
            self.assertEqual(validate_email(value), value)
        for value in ("user", "user@", "user@example", "user@example.c", "user@.com"):
            with self.assertRaises(ValidationError):
                validate_email(value)

    def test_username_rules(self):
        self.assertEqual(validate_username(" ali_01 "), "ali_01")
        for value in ("ab", "bad name", "bad-name", "a" * 21, "نام"):
            with self.assertRaises(ValidationError):
                validate_username(value)

    def test_card_fields(self):
        self.assertEqual(validate_card_number("6037991234567890"), "6037991234567890")
        self.assertEqual(validate_exp_month("12"), 12)
        self.assertEqual(validate_exp_year("1405"), 1405)
        self.assertEqual(validate_cvv2("123"), "123")
        with self.assertRaises(ValidationError):
            validate_card_number("603799123456789")
        with self.assertRaises(ValidationError):
            validate_card_number("603799123456789a")
        with self.assertRaises(ValidationError):
            validate_exp_month("13")
        with self.assertRaises(ValidationError):
            validate_exp_year("1402")
        with self.assertRaises(ValidationError):
            validate_cvv2("12")

    def test_day_time_equipment(self):
        self.assertEqual(validate_day("saturday"), "Saturday")
        self.assertEqual(validate_time("18:30"), "18:30")
        self.assertEqual(validate_equipment("Treadmill, Dumbbell, Treadmill"), ["Treadmill", "Dumbbell"])
        with self.assertRaises(ValidationError):
            validate_day("Funday")
        with self.assertRaises(ValidationError):
            validate_time("25:00")
        with self.assertRaises(ValidationError):
            validate_equipment("  ,  ")


if __name__ == "__main__":
    unittest.main()
