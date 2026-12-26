import tempfile
import unittest
from pathlib import Path

from club import ClubSystem
from club.dates import JalaliDate
from club.exceptions import (
    AuthenticationError,
    NotFoundError,
    PaymentError,
    PermissionDeniedError,
    ValidationError,
)

CARD = {
    "card": "6037991234567890",
    "exp_month": 12,
    "exp_year": 1405,
    "password": "123456",
    "cvv2": "123",
}


class ClubServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.system = ClubSystem(Path(self.temp.name) / "data")
        self.admin = self.system.auth.login("admin", "Admin@123", "manager")
        self.reza = self.system.auth.login("reza", "Member@123", "member")
        self.mina = self.system.auth.login("mina", "Member@456", "member")
        self.coach_ali = self.system.auth.login("coach_ali", "Coach@123", "coach")
        self.coach_sara = self.system.auth.login("coach_sara", "Coach@456", "coach")

    def tearDown(self):
        self.temp.cleanup()

    def test_seed_and_login(self):
        self.assertEqual(len(self.system.users.list_users()), 6)
        with self.assertRaises(AuthenticationError):
            self.system.auth.login("admin", "wrong", "manager")
        with self.assertRaises(AuthenticationError):
            self.system.auth.login("coach_ali", "Coach@123", "member")
        with self.assertRaises(AuthenticationError):
            self.system.auth.login("omid", "Member@789", "member")

    def test_generators(self):
        self.assertEqual([user.username for user in self.system.users.iter_active_members()], ["reza", "mina"])
        self.assertEqual(
            [item.class_id for item in self.system.classes.iter_coach_classes("coach_ali")],
            [2, 3],
        )
        self.assertEqual(
            [member.username for member in self.system.classes.iter_class_members(1)],
            ["reza", "mina"],
        )

    def test_user_management(self):
        user = self.system.users.add_user(
            self.admin, "member", "Charlie Brown", "charlie", "Charlie@123", "charlie@club.com", True
        )
        self.assertEqual(user.role, "member")
        self.assertIn("charlie", self.system.repo.wallets)
        with self.assertRaises(ValidationError):
            self.system.users.add_user(
                self.admin, "coach", "Other", "charlie", "Other@123", "other@club.com", True
            )
        with self.assertRaises(ValidationError):
            self.system.users.add_user(
                self.admin, "member", "Bad", "baduser", "weakpass", "bad@club.com", True
            )
        with self.assertRaises(ValidationError):
            self.system.users.add_user(
                self.admin, "member", "Bad", "baduser", "Good@123", "bad-email", True
            )
        self.system.users.edit_user(self.admin, "charlie", name="Charles Brown", email="charles@club.com")
        self.assertEqual(self.system.users.get_user("charlie").name, "Charles Brown")
        self.system.users.toggle_user(self.admin, "charlie")
        self.assertFalse(self.system.users.get_user("charlie").active)
        with self.assertRaises(AuthenticationError):
            self.system.auth.login("charlie", "Charlie@123", "member")
        self.system.users.toggle_user(self.admin, "charlie")
        self.assertTrue(self.system.users.get_user("charlie").active)
        with self.assertRaises(ValidationError):
            self.system.users.toggle_user(self.admin, "admin")
        with self.assertRaises(PermissionDeniedError):
            self.system.users.add_user(
                self.reza, "member", "X Y", "xyuser", "Xy@1234", "x@club.com", True
            )
        path = self.system.users.export_users(self.admin)
        text = Path(path).read_text(encoding="utf-8")
        self.assertIn("charlie", text)
        self.assertIn("coach_ali", text)
        logs = "\n".join(self.system.storage.read_lines("logs.txt"))
        self.assertIn("Add user", logs)
        self.assertIn("Edit user", logs)
        self.assertIn("Toggle user status", logs)

    def test_hall_management(self):
        hall = self.system.halls.add_hall(self.admin, "Swimming Pool", 12, "Pool Lane, Shower", True)
        self.assertEqual(hall.hall_id, 4)
        with self.assertRaises(ValidationError):
            self.system.halls.add_hall(self.admin, "swimming pool", 10, "Shower", True)
        with self.assertRaises(ValidationError):
            self.system.halls.edit_hall(self.admin, 1, capacity=5)
        updated = self.system.halls.edit_hall(
            self.admin, 1, name="Main Fitness Hall", capacity=40, equipment="Treadmill, Bike, Rope"
        )
        self.assertEqual(updated.name, "Main Fitness Hall")
        self.assertEqual(updated.equipment, ["Treadmill", "Bike", "Rope"])
        toggled = self.system.halls.toggle_hall(self.admin, 2)
        self.assertFalse(toggled.active)
        with self.assertRaises(ValidationError):
            self.system.classes.create_class(
                self.admin, "Evening Yoga", "Yoga", "coach_sara", 2, "Monday", "17:00", 8
            )

    def test_class_management(self):
        group_class = self.system.classes.create_class(
            self.admin, "Power Yoga", "Yoga", "coach_sara", 2, "Tuesday", "09:00", 8
        )
        self.assertTrue(group_class.active)
        with self.assertRaises(NotFoundError):
            self.system.classes.create_class(
                self.admin, "Bad", "Yoga", "nobody", 2, "Tuesday", "09:00", 8
            )
        with self.assertRaises(ValidationError):
            self.system.classes.create_class(
                self.admin, "Big", "Yoga", "coach_sara", 2, "Tuesday", "09:00", 99
            )
        with self.assertRaises(ValidationError):
            self.system.classes.edit_class(self.admin, group_class.class_id, hall_id=3)
        self.system.users.add_user(
            self.admin, "coach", "Inactive Coach", "coach_off", "Coach@789", "off@club.com", False
        )
        with self.assertRaises(ValidationError):
            self.system.classes.create_class(
                self.admin, "X", "Yoga", "coach_off", 2, "Tuesday", "09:00", 5
            )
        updated = self.system.classes.edit_class(
            self.admin,
            group_class.class_id,
            title="Power Yoga Pro",
            sport="Fitness",
            coach_username="coach_ali",
            day="Wednesday",
            time="10:30",
            capacity=6,
        )
        self.assertEqual(updated.coach_username, "coach_ali")
        self.assertEqual(updated.time, "10:30")
        toggled = self.system.classes.toggle_class(self.admin, group_class.class_id)
        self.assertFalse(toggled.active)
        self.assertIsNotNone(self.system.classes.get_class(group_class.class_id))
        self.assertNotIn(
            group_class.class_id,
            [item.class_id for item in self.system.classes.list_classes(active_only=True)],
        )

    def test_wallet_and_subscription(self):
        self.assertEqual(self.system.finance.wallet_balance(self.reza), 1_200_000)
        status, subscription = self.system.finance.subscription_status("reza")
        self.assertEqual(status, "active")
        old_end = JalaliDate.parse(subscription.end_date)
        with self.assertRaises(ValidationError):
            self.system.finance.charge_wallet(self.reza, -5, **CARD)
        with self.assertRaises(ValidationError):
            self.system.finance.charge_wallet(
                self.reza, 1000, card="1234", exp_month=12, exp_year=1405, password="123456", cvv2="123"
            )
        with self.assertRaises(ValidationError):
            self.system.finance.charge_wallet(
                self.reza, 1000, card="6037991234567890", exp_month=13, exp_year=1405, password="123456", cvv2="123"
            )
        with self.assertRaises(ValidationError):
            self.system.finance.charge_wallet(
                self.reza, 1000, card="6037991234567890", exp_month=12, exp_year=1402, password="123456", cvv2="123"
            )
        transaction = self.system.finance.charge_wallet(self.reza, 300_000, **CARD)
        self.assertEqual(transaction.tx_type, "Charge")
        self.assertTrue(transaction.tracking_code.startswith("6037991234567890"))
        self.assertEqual(self.system.finance.wallet_balance(self.reza), 1_500_000)
        purchase = self.system.finance.purchase_subscription(self.reza, "1m")
        self.assertEqual(JalaliDate.parse(purchase.start_date), old_end.add_days(1))
        self.assertEqual(self.system.finance.wallet_balance(self.reza), 1_000_000)
        self.assertEqual(len(self.system.finance.transactions(self.reza)), 4)
        tx_file = Path(self.temp.name) / "data" / "transactions" / "reza.txt"
        self.assertTrue(tx_file.exists())
        self.assertEqual(len(self.system.storage.read_lines("transactions/reza.txt")), 4)
        new_member = self.system.users.add_user(
            self.admin, "member", "Charlie Brown", "charlie", "Charlie@123", "charlie@club.com", True
        )
        self.assertEqual(self.system.finance.wallet_balance(new_member), 0)
        with self.assertRaises(PaymentError):
            self.system.finance.purchase_subscription(new_member, "1m")
        self.assertEqual(self.system.finance.subscription_status("charlie")[0], "none")
        self.assertEqual(self.system.finance.transactions(new_member), [])

    def test_manager_subscription_and_reports(self):
        subscription = self.system.finance.register_subscription(self.admin, "mina", "1m", 600_000)
        self.assertEqual(subscription.amount, 600_000)
        self.assertEqual(subscription.payment_date, JalaliDate.today().iso())
        status, latest = self.system.finance.subscription_status("mina")
        self.assertEqual(status, "active")
        self.assertEqual(latest.tracking_code, subscription.tracking_code)
        self.assertEqual(len(self.system.finance.list_payments(self.admin)), 3)
        overview = self.system.reports.overview(self.admin)
        self.assertEqual(overview["total_income"], 3_300_000)
        self.assertEqual(overview["active_members"], 2)
        self.assertEqual(overview["active_coaches"], 2)
        self.assertEqual(overview["active_classes"], 2)
        income = dict(self.system.reports.income_by_plan(self.admin))
        self.assertEqual(income["3 Months"], 2_700_000)
        self.assertEqual(income["1 Month"], 600_000)
        self.assertEqual(
            self.system.reports.most_popular_class(self.admin), ("Morning Yoga", 2)
        )
        with self.assertRaises(ValidationError):
            self.system.finance.register_subscription(self.admin, "mina", "1m", 0)
        with self.assertRaises(NotFoundError):
            self.system.finance.register_subscription(self.admin, "ghost", "1m", 1000)
        with self.assertRaises(PermissionDeniedError):
            self.system.finance.register_subscription(self.reza, "mina", "1m", 1000)

    def test_enrollment_rules(self):
        with self.assertRaises(ValidationError):
            self.system.enrollments.enroll(self.reza, 1)
        with self.assertRaises(ValidationError):
            self.system.enrollments.enroll(self.mina, 1)
        new_member = self.system.users.add_user(
            self.admin, "member", "Charlie Brown", "charlie", "Charlie@123", "charlie@club.com", True
        )
        with self.assertRaises(ValidationError):
            self.system.enrollments.enroll(new_member, 1)
        self.system.finance.charge_wallet(new_member, 1_000_000, **CARD)
        self.system.finance.purchase_subscription(new_member, "1m")
        enrollment = self.system.enrollments.enroll(new_member, 2)
        self.assertTrue(enrollment.active)
        self.assertEqual(enrollment.date, JalaliDate.today().iso())
        self.assertEqual(self.system.classes.remaining_capacity(2), 13)
        self.system.enrollments.cancel(new_member, enrollment.enrollment_id)
        cancelled = self.system.repo.find_enrollment(enrollment.enrollment_id)
        self.assertFalse(cancelled.active)
        self.assertEqual(
            len(list(self.system.enrollments.iter_member_enrollments("charlie"))), 1
        )
        self.assertEqual(self.system.classes.remaining_capacity(2), 14)
        again = self.system.enrollments.enroll(new_member, 2)
        self.assertNotEqual(again.enrollment_id, enrollment.enrollment_id)
        hall = self.system.halls.add_hall(self.admin, "Small Studio", 2, "Mat", True)
        small = self.system.classes.create_class(
            self.admin, "Small Yoga", "Yoga", "coach_sara", hall.hall_id, "Friday", "09:00", 1
        )
        self.system.enrollments.enroll(new_member, small.class_id)
        other = self.system.users.add_user(
            self.admin, "member", "Dina Smith", "dina", "Dina@1234", "dina@club.com", True
        )
        self.system.finance.charge_wallet(other, 1_000_000, **CARD)
        self.system.finance.purchase_subscription(other, "1m")
        with self.assertRaises(ValidationError):
            self.system.enrollments.enroll(other, small.class_id)
        with self.assertRaises(PermissionDeniedError):
            self.system.enrollments.cancel(other, again.enrollment_id)

    def test_training_plans(self):
        plans = self.system.training.member_plans(self.reza)
        self.assertEqual(len(plans), 2)
        with self.assertRaises(PermissionDeniedError):
            self.system.training.get_plan(self.coach_sara, 2, "reza")
        with self.assertRaises(ValidationError):
            self.system.training.add_exercise(
                self.coach_ali, 2, "mina", "Squat", 4, 10, "60 seconds", ""
            )
        with self.assertRaises(ValidationError):
            self.system.training.add_exercise(
                self.coach_ali, 2, "reza", "Squat", 0, 10, "60 seconds", ""
            )
        exercise = self.system.training.add_exercise(
            self.coach_ali, 2, "reza", "Squat", 4, 10, "90 seconds", "Keep chest up"
        )
        self.assertEqual(exercise.sets, 4)
        plan = self.system.training.get_plan(self.coach_ali, 2, "reza")
        self.assertEqual(len(plan.exercises), 2)
        updated = self.system.training.edit_exercise(
            self.coach_ali, 2, "reza", 2, reps=12, description="Slow tempo"
        )
        self.assertEqual(updated.reps, 12)
        self.assertEqual(updated.name, "Squat")
        self.assertEqual(updated.description, "Slow tempo")
        with self.assertRaises(NotFoundError):
            self.system.training.edit_exercise(self.coach_ali, 2, "reza", 9, reps=12)
        with self.assertRaises(ValidationError):
            self.system.training.edit_exercise(self.coach_ali, 2, "reza", 2, sets=0)
        self.assertEqual(len(self.system.training.member_plans(self.reza)[1][1].exercises), 2)


if __name__ == "__main__":
    unittest.main()
