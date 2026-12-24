import re

from club.exceptions import ValidationError

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{3,20}$")
NAME_PATTERN = re.compile(r"^[A-Za-z\u0600-\u06FF\u200c\s]{2,50}$")
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")
PASSWORD_PATTERN = re.compile(r"^(?=.*[A-Za-z])(?=.*\d)(?=.*[@&]).+$")
TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
CARD_PATTERN = re.compile(r"^\d{16}$")
CARD_PASSWORD_PATTERN = re.compile(r"^\d{6}$")
CVV2_PATTERN = re.compile(r"^\d{3}$")

ROLES = ("coach", "member")
DAYS = ("Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday")


def _to_int(value, label: str) -> int:
    if isinstance(value, bool):
        raise ValidationError(f"{label} must be a whole number.")
    text = str(value).strip()
    if not re.fullmatch(r"-?\d+", text):
        raise ValidationError(f"{label} must be a whole number.")
    return int(text)


def validate_text(value, label: str = "This field", max_length: int = 100) -> str:
    text = str(value).strip()
    if not text:
        raise ValidationError(f"{label} cannot be empty.")
    if len(text) > max_length:
        raise ValidationError(f"{label} must be at most {max_length} characters.")
    return text


def validate_optional_text(value, label: str = "Description", max_length: int = 300) -> str:
    text = str(value).strip()
    if len(text) > max_length:
        raise ValidationError(f"{label} must be at most {max_length} characters.")
    return text


def validate_name(value) -> str:
    text = str(value).strip()
    if not NAME_PATTERN.fullmatch(text):
        raise ValidationError("Name must be 2-50 letters and spaces.")
    return text


def validate_username(value) -> str:
    text = str(value).strip()
    if not USERNAME_PATTERN.fullmatch(text):
        raise ValidationError("Username must be 3-20 characters using only letters, digits and underscore.")
    return text


def validate_password(value) -> str:
    text = str(value)
    if not PASSWORD_PATTERN.fullmatch(text):
        raise ValidationError("Password must contain at least one English letter, one digit and one of @ or &.")
    return text


def validate_email(value) -> str:
    text = str(value).strip()
    if not EMAIL_PATTERN.fullmatch(text):
        raise ValidationError("Email must have a valid format such as name@example.com.")
    return text


def validate_role(value) -> str:
    role = str(value).strip().lower()
    if role not in ROLES:
        raise ValidationError("Role must be either coach or member.")
    return role


def validate_amount(value) -> int:
    amount = _to_int(value, "Amount")
    if amount <= 0:
        raise ValidationError("Amount must be greater than zero.")
    return amount


def validate_positive_int(value, label: str) -> int:
    number = _to_int(value, label)
    if number <= 0:
        raise ValidationError(f"{label} must be greater than zero.")
    return number


def validate_capacity(value) -> int:
    return validate_positive_int(value, "Capacity")


def validate_day(value) -> str:
    text = str(value).strip().lower()
    for day in DAYS:
        if day.lower() == text:
            return day
    raise ValidationError("Day must be one of: " + ", ".join(DAYS) + ".")


def validate_time(value) -> str:
    text = str(value).strip()
    if not TIME_PATTERN.fullmatch(text):
        raise ValidationError("Time must use the HH:MM format, for example 18:30.")
    return text


def validate_equipment(value) -> list[str]:
    if isinstance(value, str):
        items = value.split(",")
    else:
        items = list(value)
    cleaned = []
    for item in items:
        text = str(item).strip()
        if text and text not in cleaned:
            cleaned.append(text)
    if not cleaned:
        raise ValidationError("At least one equipment item is required.")
    return cleaned


def validate_card_number(value) -> str:
    text = str(value).strip()
    if not CARD_PATTERN.fullmatch(text):
        raise ValidationError("Card number must be exactly 16 digits.")
    return text


def validate_exp_month(value) -> int:
    month = _to_int(value, "Expiration month")
    if not 1 <= month <= 12:
        raise ValidationError("Expiration month must be between 1 and 12.")
    return month


def validate_exp_year(value) -> int:
    year = _to_int(value, "Expiration year")
    if not 1403 <= year <= 1408:
        raise ValidationError("Expiration year must be between 1403 and 1408.")
    return year


def validate_card_password(value) -> str:
    text = str(value).strip()
    if not CARD_PASSWORD_PATTERN.fullmatch(text):
        raise ValidationError("Card password must be exactly 6 digits.")
    return text


def validate_cvv2(value) -> str:
    text = str(value).strip()
    if not CVV2_PATTERN.fullmatch(text):
        raise ValidationError("CVV2 must be exactly 3 digits.")
    return text
