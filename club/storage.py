from __future__ import annotations

import json
import os
import random
from datetime import datetime
from pathlib import Path

from club.models import (
    Enrollment,
    GroupClass,
    Hall,
    Subscription,
    TrainingPlan,
    Transaction,
    User,
    Wallet,
)


class JsonStorage:
    def __init__(self, data_dir="data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, filename: str) -> Path:
        return self.data_dir / filename

    def exists(self, filename: str) -> bool:
        return self._path(filename).exists()

    def read(self, filename: str, default):
        path = self._path(filename)
        if not path.exists():
            return default
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def write(self, filename: str, data) -> None:
        path = self._path(filename)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = path.with_name(path.name + ".tmp")
        with temp_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
        os.replace(temp_path, path)

    def write_text(self, filename: str, content: str) -> None:
        path = self._path(filename)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def append_line(self, filename: str, line: str) -> None:
        path = self._path(filename)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as file:
            file.write(line.rstrip("\n") + "\n")

    def read_lines(self, filename: str) -> list[str]:
        path = self._path(filename)
        if not path.exists():
            return []
        return [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


class ClubRepository:
    def __init__(self, storage: JsonStorage):
        self.storage = storage
        self.users = [User.from_dict(item) for item in storage.read("users.json", [])]
        self.halls = [Hall.from_dict(item) for item in storage.read("halls.json", [])]
        self.classes = [GroupClass.from_dict(item) for item in storage.read("classes.json", [])]
        self.enrollments = [Enrollment.from_dict(item) for item in storage.read("enrollments.json", [])]
        self.subscriptions = [Subscription.from_dict(item) for item in storage.read("subscriptions.json", [])]
        self.plans = [TrainingPlan.from_dict(item) for item in storage.read("plans.json", [])]
        raw_wallets = storage.read("wallets.json", {})
        self.wallets = {owner: Wallet(owner, balance) for owner, balance in raw_wallets.items()}

    def save_users(self) -> None:
        self.storage.write("users.json", [user.to_dict() for user in self.users])

    def save_halls(self) -> None:
        self.storage.write("halls.json", [hall.to_dict() for hall in self.halls])

    def save_classes(self) -> None:
        self.storage.write("classes.json", [group_class.to_dict() for group_class in self.classes])

    def save_enrollments(self) -> None:
        self.storage.write("enrollments.json", [enrollment.to_dict() for enrollment in self.enrollments])

    def save_subscriptions(self) -> None:
        self.storage.write("subscriptions.json", [subscription.to_dict() for subscription in self.subscriptions])

    def save_plans(self) -> None:
        self.storage.write("plans.json", [plan.to_dict() for plan in self.plans])

    def save_wallets(self) -> None:
        self.storage.write("wallets.json", {owner: wallet.balance for owner, wallet in self.wallets.items()})

    def next_id(self, items, attribute: str) -> int:
        return max((getattr(item, attribute) for item in items), default=0) + 1

    def find_user(self, username: str) -> User | None:
        return next((user for user in self.users if user.username == username), None)

    def find_hall(self, hall_id: int) -> Hall | None:
        return next((hall for hall in self.halls if hall.hall_id == hall_id), None)

    def find_class(self, class_id: int) -> GroupClass | None:
        return next((item for item in self.classes if item.class_id == class_id), None)

    def find_enrollment(self, enrollment_id: int) -> Enrollment | None:
        return next((item for item in self.enrollments if item.enrollment_id == enrollment_id), None)

    def find_plan(self, class_id: int, member_username: str) -> TrainingPlan | None:
        return next(
            (plan for plan in self.plans if plan.class_id == class_id and plan.member_username == member_username),
            None,
        )

    def ensure_wallet(self, username: str) -> Wallet:
        wallet = self.wallets.get(username)
        if wallet is None:
            wallet = Wallet(username, 0)
            self.wallets[username] = wallet
            self.save_wallets()
        return wallet

    def iter_users(self, role: str | None = None, active_only: bool = False):
        for user in self.users:
            if role is not None and user.role != role:
                continue
            if active_only and not user.active:
                continue
            yield user

    def iter_coach_classes(self, coach_username: str):
        for group_class in self.classes:
            if group_class.coach_username == coach_username:
                yield group_class

    def iter_class_enrollments(self, class_id: int, active_only: bool = False):
        for enrollment in self.enrollments:
            if enrollment.class_id != class_id:
                continue
            if active_only and not enrollment.active:
                continue
            yield enrollment

    def new_tracking_code(self) -> str:
        used = {subscription.tracking_code for subscription in self.subscriptions}
        used |= {enrollment.tracking_code for enrollment in self.enrollments}
        while True:
            code = str(random.randint(1_000_000_000, 9_999_999_999))
            if code not in used:
                return code

    def add_log(self, username: str, action: str) -> None:
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.storage.append_line("logs.txt", f"[{stamp}] {username} | {action}")

    def append_transaction(self, member_username: str, transaction: Transaction) -> None:
        self.storage.append_line(f"transactions/{member_username}.txt", transaction.to_line())

    def read_transactions(self, member_username: str) -> list[Transaction]:
        transactions = []
        for line in self.storage.read_lines(f"transactions/{member_username}.txt"):
            try:
                transactions.append(Transaction.from_line(line))
            except ValueError:
                continue
        return transactions

    def export_users(self) -> str:
        rows = [("Name", "Username", "Role", "Email", "Status")]
        for user in self.users:
            rows.append((user.name, user.username, user.role, user.email, "Active" if user.active else "Inactive"))
        widths = [max(len(str(row[index])) for row in rows) for index in range(len(rows[0]))]
        lines = [" | ".join(str(row[index]).ljust(widths[index]) for index in range(len(widths))) for row in rows]
        lines.insert(1, "-+-".join("-" * width for width in widths))
        self.storage.write_text("users.txt", "\n".join(lines) + "\n")
        return str(self.storage.data_dir / "users.txt")
