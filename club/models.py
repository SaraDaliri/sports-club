from __future__ import annotations

import hashlib

from club.exceptions import PaymentError


class User:
    role = "user"

    def __init__(self, user_id, name, username, password_hash, email, active=True):
        self.user_id = user_id
        self.name = name
        self.username = username
        self.password_hash = password_hash
        self.email = email
        self.active = bool(active)

    @staticmethod
    def hash_password(raw_password: str) -> str:
        return hashlib.sha256(raw_password.encode("utf-8")).hexdigest()

    def check_password(self, raw_password: str) -> bool:
        return self.password_hash == self.hash_password(raw_password)

    def set_password(self, raw_password: str) -> None:
        self.password_hash = self.hash_password(raw_password)

    def to_dict(self) -> dict:
        return {
            "id": self.user_id,
            "role": self.role,
            "name": self.name,
            "username": self.username,
            "password": self.password_hash,
            "email": self.email,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "User":
        targets = {"manager": Manager, "coach": Coach, "member": Member}
        target = targets.get(data.get("role"))
        if target is None:
            raise ValueError("Unknown user role in data file.")
        return target(
            data["id"],
            data["name"],
            data["username"],
            data["password"],
            data["email"],
            data.get("active", True),
        )


class Manager(User):
    role = "manager"


class Coach(User):
    role = "coach"


class Member(User):
    role = "member"


class Hall:
    def __init__(self, hall_id, name, capacity, equipment, active=True):
        self.hall_id = hall_id
        self.name = name
        self.capacity = capacity
        self.equipment = list(equipment)
        self.active = bool(active)

    def to_dict(self) -> dict:
        return {
            "id": self.hall_id,
            "name": self.name,
            "capacity": self.capacity,
            "equipment": self.equipment,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Hall":
        return cls(
            data["id"],
            data["name"],
            data["capacity"],
            data.get("equipment", []),
            data.get("active", True),
        )


class GroupClass:
    def __init__(self, class_id, title, sport, coach_username, hall_id, day, time, capacity, active=True):
        self.class_id = class_id
        self.title = title
        self.sport = sport
        self.coach_username = coach_username
        self.hall_id = hall_id
        self.day = day
        self.time = time
        self.capacity = capacity
        self.active = bool(active)

    def to_dict(self) -> dict:
        return {
            "id": self.class_id,
            "title": self.title,
            "sport": self.sport,
            "coach": self.coach_username,
            "hall_id": self.hall_id,
            "day": self.day,
            "time": self.time,
            "capacity": self.capacity,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "GroupClass":
        return cls(
            data["id"],
            data["title"],
            data["sport"],
            data["coach"],
            data["hall_id"],
            data["day"],
            data["time"],
            data["capacity"],
            data.get("active", True),
        )


class Enrollment:
    def __init__(self, enrollment_id, class_id, member_username, date, active=True, tracking_code=""):
        self.enrollment_id = enrollment_id
        self.class_id = class_id
        self.member_username = member_username
        self.date = date
        self.active = bool(active)
        self.tracking_code = tracking_code

    def to_dict(self) -> dict:
        return {
            "id": self.enrollment_id,
            "class_id": self.class_id,
            "member": self.member_username,
            "date": self.date,
            "active": self.active,
            "tracking": self.tracking_code,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Enrollment":
        return cls(
            data["id"],
            data["class_id"],
            data["member"],
            data["date"],
            data.get("active", True),
            data.get("tracking", ""),
        )


class SubscriptionPlan:
    def __init__(self, key, title, months, price):
        self.key = key
        self.title = title
        self.months = months
        self.price = price


PLAN_OPTIONS = (
    SubscriptionPlan("1m", "1 Month", 1, 500_000),
    SubscriptionPlan("3m", "3 Months", 3, 1_350_000),
    SubscriptionPlan("6m", "6 Months", 6, 2_400_000),
)


class Subscription:
    def __init__(
        self,
        tracking_code,
        member_username,
        plan_key,
        months,
        amount,
        payment_date,
        start_date,
        end_date,
        source="member",
    ):
        self.tracking_code = tracking_code
        self.member_username = member_username
        self.plan_key = plan_key
        self.months = months
        self.amount = amount
        self.payment_date = payment_date
        self.start_date = start_date
        self.end_date = end_date
        self.source = source

    @property
    def plan_title(self) -> str:
        for plan in PLAN_OPTIONS:
            if plan.key == self.plan_key:
                return plan.title
        return self.plan_key

    def to_dict(self) -> dict:
        return {
            "tracking": self.tracking_code,
            "member": self.member_username,
            "plan": self.plan_key,
            "months": self.months,
            "amount": self.amount,
            "payment_date": self.payment_date,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "source": self.source,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Subscription":
        return cls(
            data["tracking"],
            data["member"],
            data["plan"],
            data["months"],
            data["amount"],
            data["payment_date"],
            data["start_date"],
            data["end_date"],
            data.get("source", "member"),
        )


class Exercise:
    def __init__(self, name, sets, reps, rest, description=""):
        self.name = name
        self.sets = sets
        self.reps = reps
        self.rest = rest
        self.description = description

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "sets": self.sets,
            "reps": self.reps,
            "rest": self.rest,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Exercise":
        return cls(
            data["name"],
            data["sets"],
            data["reps"],
            data["rest"],
            data.get("description", ""),
        )


class TrainingPlan:
    def __init__(self, class_id, member_username, exercises=None):
        self.class_id = class_id
        self.member_username = member_username
        self.exercises = list(exercises or [])

    def to_dict(self) -> dict:
        return {
            "class_id": self.class_id,
            "member": self.member_username,
            "exercises": [exercise.to_dict() for exercise in self.exercises],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "TrainingPlan":
        exercises = [Exercise.from_dict(item) for item in data.get("exercises", [])]
        return cls(data["class_id"], data["member"], exercises)


class Wallet:
    def __init__(self, owner, balance=0):
        self.owner = owner
        self.balance = balance

    def deposit(self, amount: int) -> None:
        self.balance += amount

    def withdraw(self, amount: int) -> None:
        if amount > self.balance:
            raise PaymentError("Insufficient wallet balance.")
        self.balance -= amount


class Transaction:
    CHARGE = "Charge"
    PAYMENT = "Payment"

    def __init__(self, tx_type, amount, date, description, tracking_code):
        self.tx_type = tx_type
        self.amount = amount
        self.date = date
        self.description = description
        self.tracking_code = tracking_code

    def to_line(self) -> str:
        fields = [self.tx_type, str(self.amount), self.date, self.description, self.tracking_code]
        return "\t".join(field.replace("\t", " ").replace("\n", " ") for field in fields)

    @classmethod
    def from_line(cls, line: str) -> "Transaction":
        parts = line.rstrip("\n").split("\t")
        if len(parts) != 5:
            raise ValueError("Malformed transaction line.")
        tx_type, amount, date, description, tracking_code = parts
        return cls(tx_type, int(amount), date, description, tracking_code)
