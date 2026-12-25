from __future__ import annotations

from datetime import date, timedelta
from functools import total_ordering


def _is_gregorian_leap(year: int) -> bool:
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def gregorian_to_jalali(gy: int, gm: int, gd: int) -> tuple[int, int, int]:
    month_days = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy - 1600
    gm2 = gm - 1
    gd2 = gd - 1
    days = 365 * gy2 + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400
    days += month_days[gm2] + gd2
    if gm > 2 and _is_gregorian_leap(gy):
        days += 1
    days -= 79
    cycles = days // 12053
    days %= 12053
    jy = 979 + 33 * cycles + 4 * (days // 1461)
    days %= 1461
    if days >= 366:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + days // 31
        jd = 1 + days % 31
    else:
        days -= 186
        jm = 7 + days // 30
        jd = 1 + days % 30
    return jy, jm, jd


def jalali_to_gregorian(jy: int, jm: int, jd: int) -> tuple[int, int, int]:
    jy += 1595
    days = -355668 + 365 * jy + (jy // 33) * 8 + ((jy % 33) + 3) // 4 + jd
    if jm < 7:
        days += (jm - 1) * 31
    else:
        days += (jm - 7) * 30 + 186
    gy = 400 * (days // 146097)
    days %= 146097
    if days > 36524:
        days -= 1
        gy += 100 * (days // 36524)
        days %= 36524
        if days >= 365:
            days += 1
    gy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        gy += (days - 1) // 365
        days = (days - 1) % 365
    gd = days + 1
    lengths = [31, 29 if _is_gregorian_leap(gy) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    gm = 1
    for length in lengths:
        if gd <= length:
            break
        gd -= length
        gm += 1
    return gy, gm, gd


def is_jalali_leap(year: int) -> bool:
    return gregorian_to_jalali(*jalali_to_gregorian(year, 12, 30)) == (year, 12, 30)


def days_in_jalali_month(year: int, month: int) -> int:
    if month <= 6:
        return 31
    if month <= 11:
        return 30
    return 30 if is_jalali_leap(year) else 29


@total_ordering
class JalaliDate:
    __slots__ = ("year", "month", "day")

    def __init__(self, year: int, month: int, day: int):
        if not 1 <= month <= 12:
            raise ValueError("Month must be between 1 and 12.")
        if not 1 <= day <= days_in_jalali_month(year, month):
            raise ValueError("Day is out of range for the given month.")
        self.year = year
        self.month = month
        self.day = day

    @classmethod
    def today(cls) -> "JalaliDate":
        return cls.from_gregorian(date.today())

    @classmethod
    def from_gregorian(cls, value: date) -> "JalaliDate":
        return cls(*gregorian_to_jalali(value.year, value.month, value.day))

    @classmethod
    def parse(cls, value: str) -> "JalaliDate":
        parts = value.strip().split("-")
        if len(parts) != 3 or not all(part.isdigit() for part in parts):
            raise ValueError("Date must use the YYYY-MM-DD format.")
        year, month, day = (int(part) for part in parts)
        return cls(year, month, day)

    def to_gregorian(self) -> date:
        return date(*jalali_to_gregorian(self.year, self.month, self.day))

    def iso(self) -> str:
        return f"{self.year:04d}-{self.month:02d}-{self.day:02d}"

    def add_days(self, days: int) -> "JalaliDate":
        return JalaliDate.from_gregorian(self.to_gregorian() + timedelta(days=days))

    def add_months(self, months: int) -> "JalaliDate":
        total = self.year * 12 + (self.month - 1) + months
        year, month_index = divmod(total, 12)
        month = month_index + 1
        day = min(self.day, days_in_jalali_month(year, month))
        return JalaliDate(year, month, day)

    def _key(self) -> tuple[int, int, int]:
        return self.year, self.month, self.day

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, JalaliDate):
            return NotImplemented
        return self._key() == other._key()

    def __lt__(self, other: "JalaliDate") -> bool:
        return self._key() < other._key()

    def __hash__(self) -> int:
        return hash(self._key())

    def __str__(self) -> str:
        return self.iso()

    def __repr__(self) -> str:
        return f"JalaliDate({self.year}, {self.month}, {self.day})"
