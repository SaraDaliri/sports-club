from __future__ import annotations

from Bank import API
from club.dates import JalaliDate
from club.decorators import log_action
from club.exceptions import (
    AuthenticationError,
    NotFoundError,
    PaymentError,
    PermissionDeniedError,
    ValidationError,
)
from club.models import (
    Coach,
    Enrollment,
    Exercise,
    GroupClass,
    Hall,
    Member,
    PLAN_OPTIONS,
    Subscription,
    SubscriptionPlan,
    TrainingPlan,
    Transaction,
    User,
)
from club.storage import ClubRepository
from club.validators import (
    validate_amount,
    validate_capacity,
    validate_card_number,
    validate_card_password,
    validate_cvv2,
    validate_day,
    validate_email,
    validate_equipment,
    validate_exp_month,
    validate_exp_year,
    validate_name,
    validate_optional_text,
    validate_password,
    validate_positive_int,
    validate_role,
    validate_text,
    validate_time,
    validate_username,
)


def require_role(actor, role: str) -> None:
    if actor is None or getattr(actor, "role", None) != role:
        raise PermissionDeniedError("You do not have permission to perform this action.")


class AuthService:
    def __init__(self, repo: ClubRepository):
        self.repo = repo

    def login(self, username, password, role: str) -> User:
        username = str(username).strip()
        user = self.repo.find_user(username)
        if user is None or user.role != role or not user.check_password(str(password)):
            raise AuthenticationError("Invalid username or password.")
        if not user.active:
            raise AuthenticationError("This account is inactive. Please contact the club manager.")
        self.repo.add_log(user.username, "Logged in")
        return user


class UserService:
    def __init__(self, repo: ClubRepository):
        self.repo = repo

    def get_user(self, username) -> User:
        user = self.repo.find_user(str(username).strip())
        if user is None:
            raise NotFoundError("User not found.")
        return user

    def iter_active_members(self):
        for user in self.repo.iter_users(role="member", active_only=True):
            yield user

    def list_users(self, role: str | None = None) -> list[User]:
        return list(self.repo.iter_users(role=role))

    @log_action("Add user")
    def add_user(self, actor, role, name, username, password, email, active=True) -> User:
        require_role(actor, "manager")
        role = validate_role(role)
        name = validate_name(name)
        username = validate_username(username)
        password = validate_password(password)
        email = validate_email(email)
        if self.repo.find_user(username) is not None:
            raise ValidationError("Username already exists.")
        user_class = Coach if role == "coach" else Member
        user = user_class(
            self.repo.next_id(self.repo.users, "user_id"),
            name,
            username,
            User.hash_password(password),
            email,
            bool(active),
        )
        self.repo.users.append(user)
        self.repo.save_users()
        if role == "member":
            self.repo.ensure_wallet(username)
        return user

    @log_action("Edit user")
    def edit_user(self, actor, username, name=None, password=None, email=None, active=None) -> User:
        require_role(actor, "manager")
        user = self.get_user(username)
        if user.role == "manager":
            raise ValidationError("The manager account cannot be edited here.")
        if name is not None:
            user.name = validate_name(name)
        if password is not None:
            user.set_password(validate_password(password))
        if email is not None:
            user.email = validate_email(email)
        if active is not None:
            user.active = bool(active)
        self.repo.save_users()
        return user

    @log_action("Toggle user status")
    def toggle_user(self, actor, username) -> User:
        require_role(actor, "manager")
        user = self.get_user(username)
        if user.role == "manager":
            raise ValidationError("The manager account cannot be deactivated.")
        user.active = not user.active
        self.repo.save_users()
        return user

    def export_users(self, actor) -> str:
        require_role(actor, "manager")
        return self.repo.export_users()


class HallService:
    def __init__(self, repo: ClubRepository):
        self.repo = repo

    def get_hall(self, hall_id) -> Hall:
        hall_id = validate_positive_int(hall_id, "Hall ID")
        hall = self.repo.find_hall(hall_id)
        if hall is None:
            raise NotFoundError("Hall not found.")
        return hall

    def list_halls(self, active_only: bool = False) -> list[Hall]:
        return [hall for hall in self.repo.halls if not active_only or hall.active]

    @log_action("Add hall")
    def add_hall(self, actor, name, capacity, equipment, active=True) -> Hall:
        require_role(actor, "manager")
        name = validate_text(name, "Hall name", 60)
        capacity = validate_capacity(capacity)
        equipment = validate_equipment(equipment)
        if any(hall.name.lower() == name.lower() for hall in self.repo.halls):
            raise ValidationError("A hall with this name already exists.")
        hall = Hall(
            self.repo.next_id(self.repo.halls, "hall_id"),
            name,
            capacity,
            equipment,
            bool(active),
        )
        self.repo.halls.append(hall)
        self.repo.save_halls()
        return hall

    @log_action("Edit hall")
    def edit_hall(self, actor, hall_id, name=None, capacity=None, equipment=None) -> Hall:
        require_role(actor, "manager")
        hall = self.get_hall(hall_id)
        new_name = validate_text(name, "Hall name", 60) if name is not None else hall.name
        if any(
            other.hall_id != hall.hall_id and other.name.lower() == new_name.lower()
            for other in self.repo.halls
        ):
            raise ValidationError("A hall with this name already exists.")
        new_capacity = validate_capacity(capacity) if capacity is not None else hall.capacity
        new_equipment = validate_equipment(equipment) if equipment is not None else hall.equipment
        for group_class in self.repo.classes:
            if group_class.hall_id == hall.hall_id and group_class.capacity > new_capacity:
                raise ValidationError(
                    f"Hall capacity cannot be less than the capacity of class '{group_class.title}'."
                )
        hall.name = new_name
        hall.capacity = new_capacity
        hall.equipment = new_equipment
        self.repo.save_halls()
        return hall

    @log_action("Toggle hall status")
    def toggle_hall(self, actor, hall_id) -> Hall:
        require_role(actor, "manager")
        hall = self.get_hall(hall_id)
        hall.active = not hall.active
        self.repo.save_halls()
        return hall


class ClassService:
    def __init__(self, repo: ClubRepository):
        self.repo = repo

    def get_class(self, class_id) -> GroupClass:
        class_id = validate_positive_int(class_id, "Class ID")
        group_class = self.repo.find_class(class_id)
        if group_class is None:
            raise NotFoundError("Class not found.")
        return group_class

    def list_classes(self, active_only: bool = False) -> list[GroupClass]:
        return [item for item in self.repo.classes if not active_only or item.active]

    def iter_coach_classes(self, coach_username: str):
        for group_class in self.repo.iter_coach_classes(coach_username):
            yield group_class

    def iter_class_members(self, class_id: int):
        for enrollment in self.repo.iter_class_enrollments(class_id, active_only=True):
            member = self.repo.find_user(enrollment.member_username)
            if member is not None:
                yield member

    def enrolled_count(self, class_id: int) -> int:
        return sum(1 for _ in self.repo.iter_class_enrollments(class_id, active_only=True))

    def remaining_capacity(self, class_id: int) -> int:
        group_class = self.get_class(class_id)
        return max(group_class.capacity - self.enrolled_count(group_class.class_id), 0)

    def _require_active_coach(self, username) -> User:
        coach = self.repo.find_user(str(username).strip())
        if coach is None or coach.role != "coach":
            raise NotFoundError("Coach not found.")
        if not coach.active:
            raise ValidationError("Selected coach is inactive.")
        return coach

    def _require_active_hall(self, hall_id) -> Hall:
        hall_id = validate_positive_int(hall_id, "Hall ID")
        hall = self.repo.find_hall(hall_id)
        if hall is None:
            raise NotFoundError("Hall not found.")
        if not hall.active:
            raise ValidationError("Selected hall is inactive.")
        return hall

    @log_action("Create class")
    def create_class(self, actor, title, sport, coach_username, hall_id, day, time, capacity) -> GroupClass:
        require_role(actor, "manager")
        title = validate_text(title, "Class title", 80)
        sport = validate_text(sport, "Sport type", 40)
        coach = self._require_active_coach(coach_username)
        hall = self._require_active_hall(hall_id)
        day = validate_day(day)
        time = validate_time(time)
        capacity = validate_capacity(capacity)
        if capacity > hall.capacity:
            raise ValidationError(f"Class capacity cannot exceed the hall capacity ({hall.capacity}).")
        group_class = GroupClass(
            self.repo.next_id(self.repo.classes, "class_id"),
            title,
            sport,
            coach.username,
            hall.hall_id,
            day,
            time,
            capacity,
            True,
        )
        self.repo.classes.append(group_class)
        self.repo.save_classes()
        return group_class

    @log_action("Edit class")
    def edit_class(
        self,
        actor,
        class_id,
        title=None,
        sport=None,
        coach_username=None,
        hall_id=None,
        day=None,
        time=None,
        capacity=None,
    ) -> GroupClass:
        require_role(actor, "manager")
        group_class = self.get_class(class_id)
        new_title = validate_text(title, "Class title", 80) if title is not None else group_class.title
        new_sport = validate_text(sport, "Sport type", 40) if sport is not None else group_class.sport
        new_coach = group_class.coach_username
        if coach_username is not None:
            new_coach = self._require_active_coach(coach_username).username
        new_hall_id = group_class.hall_id
        if hall_id is not None:
            new_hall_id = self._require_active_hall(hall_id).hall_id
        new_day = validate_day(day) if day is not None else group_class.day
        new_time = validate_time(time) if time is not None else group_class.time
        new_capacity = validate_capacity(capacity) if capacity is not None else group_class.capacity
        hall = self.repo.find_hall(new_hall_id)
        if hall is not None and new_capacity > hall.capacity:
            raise ValidationError(f"Class capacity cannot exceed the hall capacity ({hall.capacity}).")
        if new_capacity < self.enrolled_count(group_class.class_id):
            raise ValidationError("Capacity cannot be less than the number of currently enrolled members.")
        group_class.title = new_title
        group_class.sport = new_sport
        group_class.coach_username = new_coach
        group_class.hall_id = new_hall_id
        group_class.day = new_day
        group_class.time = new_time
        group_class.capacity = new_capacity
        self.repo.save_classes()
        return group_class

    @log_action("Toggle class status")
    def toggle_class(self, actor, class_id) -> GroupClass:
        require_role(actor, "manager")
        group_class = self.get_class(class_id)
        group_class.active = not group_class.active
        self.repo.save_classes()
        return group_class


class EnrollmentService:
    def __init__(self, repo: ClubRepository, finance: "FinanceService"):
        self.repo = repo
        self.finance = finance

    def iter_member_enrollments(self, member_username: str, active_only: bool = False):
        for enrollment in self.repo.enrollments:
            if enrollment.member_username != member_username:
                continue
            if active_only and not enrollment.active:
                continue
            yield enrollment

    @log_action("Enroll in class")
    def enroll(self, actor, class_id) -> Enrollment:
        require_role(actor, "member")
        class_id = validate_positive_int(class_id, "Class ID")
        group_class = self.repo.find_class(class_id)
        if group_class is None:
            raise NotFoundError("Class not found.")
        if not group_class.active:
            raise ValidationError("This class is not active.")
        status, _ = self.finance.subscription_status(actor.username)
        if status == "expired":
            raise ValidationError("Your subscription is expired. Please renew it first.")
        if status != "active":
            raise ValidationError("An active subscription is required to enroll in classes.")
        active_count = sum(
            1 for _ in self.repo.iter_class_enrollments(class_id, active_only=True)
        )
        if active_count >= group_class.capacity:
            raise ValidationError("This class is full.")
        already = any(
            enrollment.member_username == actor.username
            for enrollment in self.repo.iter_class_enrollments(class_id, active_only=True)
        )
        if already:
            raise ValidationError("You are already enrolled in this class.")
        enrollment = Enrollment(
            self.repo.next_id(self.repo.enrollments, "enrollment_id"),
            class_id,
            actor.username,
            JalaliDate.today().iso(),
            True,
            self.repo.new_tracking_code(),
        )
        self.repo.enrollments.append(enrollment)
        self.repo.save_enrollments()
        return enrollment

    @log_action("Cancel enrollment")
    def cancel(self, actor, enrollment_id) -> Enrollment:
        require_role(actor, "member")
        enrollment_id = validate_positive_int(enrollment_id, "Enrollment ID")
        enrollment = self.repo.find_enrollment(enrollment_id)
        if enrollment is None:
            raise NotFoundError("Enrollment not found.")
        if enrollment.member_username != actor.username:
            raise PermissionDeniedError("You can only cancel your own enrollments.")
        if not enrollment.active:
            raise ValidationError("This enrollment is already inactive.")
        enrollment.active = False
        self.repo.save_enrollments()
        return enrollment


class TrainingService:
    def __init__(self, repo: ClubRepository):
        self.repo = repo

    def _require_own_class(self, actor, class_id) -> GroupClass:
        require_role(actor, "coach")
        class_id = validate_positive_int(class_id, "Class ID")
        group_class = self.repo.find_class(class_id)
        if group_class is None:
            raise NotFoundError("Class not found.")
        if group_class.coach_username != actor.username:
            raise PermissionDeniedError("You can only manage classes assigned to you.")
        return group_class

    def _require_enrolled_member(self, class_id: int, member_username) -> User:
        member = self.repo.find_user(str(member_username).strip())
        if member is None or member.role != "member":
            raise NotFoundError("Member not found.")
        enrolled = any(
            enrollment.member_username == member.username
            for enrollment in self.repo.iter_class_enrollments(class_id, active_only=True)
        )
        if not enrolled:
            raise ValidationError("Member is not actively enrolled in this class.")
        return member

    def get_plan(self, actor, class_id, member_username) -> TrainingPlan | None:
        group_class = self._require_own_class(actor, class_id)
        member = self._require_enrolled_member(group_class.class_id, member_username)
        return self.repo.find_plan(group_class.class_id, member.username)

    @log_action("Add exercise")
    def add_exercise(self, actor, class_id, member_username, name, sets, reps, rest, description="") -> Exercise:
        group_class = self._require_own_class(actor, class_id)
        member = self._require_enrolled_member(group_class.class_id, member_username)
        exercise = Exercise(
            validate_text(name, "Exercise name", 80),
            validate_positive_int(sets, "Sets"),
            validate_positive_int(reps, "Reps"),
            validate_text(rest, "Rest time", 40),
            validate_optional_text(description, "Description", 300),
        )
        plan = self.repo.find_plan(group_class.class_id, member.username)
        if plan is None:
            plan = TrainingPlan(group_class.class_id, member.username)
            self.repo.plans.append(plan)
        plan.exercises.append(exercise)
        self.repo.save_plans()
        return exercise

    @log_action("Edit exercise")
    def edit_exercise(
        self,
        actor,
        class_id,
        member_username,
        exercise_number,
        name=None,
        sets=None,
        reps=None,
        rest=None,
        description=None,
    ) -> Exercise:
        group_class = self._require_own_class(actor, class_id)
        member = self._require_enrolled_member(group_class.class_id, member_username)
        plan = self.repo.find_plan(group_class.class_id, member.username)
        number = validate_positive_int(exercise_number, "Exercise number")
        if plan is None or not 1 <= number <= len(plan.exercises):
            raise NotFoundError("Exercise not found.")
        exercise = plan.exercises[number - 1]
        if name is not None:
            exercise.name = validate_text(name, "Exercise name", 80)
        if sets is not None:
            exercise.sets = validate_positive_int(sets, "Sets")
        if reps is not None:
            exercise.reps = validate_positive_int(reps, "Reps")
        if rest is not None:
            exercise.rest = validate_text(rest, "Rest time", 40)
        if description is not None:
            exercise.description = validate_optional_text(description, "Description", 300)
        self.repo.save_plans()
        return exercise

    def member_plans(self, actor) -> list[tuple[GroupClass, TrainingPlan]]:
        require_role(actor, "member")
        result = []
        for plan in self.repo.plans:
            if plan.member_username != actor.username:
                continue
            group_class = self.repo.find_class(plan.class_id)
            if group_class is not None:
                result.append((group_class, plan))
        return result


class FinanceService:
    def __init__(self, repo: ClubRepository, bank_api=None, plans=None):
        self.repo = repo
        self.bank = bank_api or API()
        self.plans = tuple(plans or PLAN_OPTIONS)
        self._plan_map = {plan.key: plan for plan in self.plans}

    def list_plans(self) -> tuple[SubscriptionPlan, ...]:
        return self.plans

    def get_plan(self, plan_key) -> SubscriptionPlan:
        plan = self._plan_map.get(str(plan_key).strip())
        if plan is None:
            raise ValidationError("Invalid subscription plan.")
        return plan

    def wallet_balance(self, actor) -> int:
        require_role(actor, "member")
        return self.repo.ensure_wallet(actor.username).balance

    def transactions(self, actor) -> list[Transaction]:
        require_role(actor, "member")
        return self.repo.read_transactions(actor.username)

    def latest_subscription(self, member_username: str) -> Subscription | None:
        subscriptions = [
            item for item in self.repo.subscriptions if item.member_username == member_username
        ]
        if not subscriptions:
            return None
        return max(subscriptions, key=lambda item: item.end_date)

    def subscription_status(self, member_username: str) -> tuple[str, Subscription | None]:
        latest = self.latest_subscription(member_username)
        if latest is None:
            return "none", None
        if latest.end_date >= JalaliDate.today().iso():
            return "active", latest
        return "expired", latest

    def get_active_subscription(self, member_username: str) -> Subscription | None:
        status, subscription = self.subscription_status(member_username)
        if status == "active":
            return subscription
        return None

    def _calculate_period(self, member_username: str, months: int) -> tuple[JalaliDate, JalaliDate]:
        today = JalaliDate.today()
        latest = self.latest_subscription(member_username)
        if latest is not None and latest.end_date >= today.iso():
            start = JalaliDate.parse(latest.end_date).add_days(1)
        else:
            start = today
        return start, start.add_months(months)

    @log_action("Charge wallet")
    def charge_wallet(self, actor, amount, card, exp_month, exp_year, password, cvv2) -> Transaction:
        require_role(actor, "member")
        amount = validate_amount(amount)
        card = validate_card_number(card)
        exp_month = validate_exp_month(exp_month)
        exp_year = validate_exp_year(exp_year)
        card_password = validate_card_password(password)
        cvv2 = validate_cvv2(cvv2)
        try:
            payment_id = self.bank.pay(card, exp_month, exp_year, card_password, cvv2, amount)
        except ValueError as exc:
            raise PaymentError("Card validation failed. Please check your card details.") from exc
        wallet = self.repo.ensure_wallet(actor.username)
        wallet.deposit(amount)
        self.repo.save_wallets()
        transaction = Transaction(
            Transaction.CHARGE,
            amount,
            JalaliDate.today().iso(),
            "Wallet charge",
            str(payment_id),
        )
        self.repo.append_transaction(actor.username, transaction)
        return transaction

    @log_action("Pay subscription")
    def purchase_subscription(self, actor, plan_key) -> Subscription:
        require_role(actor, "member")
        plan = self.get_plan(plan_key)
        wallet = self.repo.ensure_wallet(actor.username)
        if wallet.balance < plan.price:
            raise PaymentError(
                f"Insufficient wallet balance. Plan price is {plan.price:,} and your balance is {wallet.balance:,}."
            )
        start, end = self._calculate_period(actor.username, plan.months)
        today = JalaliDate.today().iso()
        tracking = self.repo.new_tracking_code()
        wallet.withdraw(plan.price)
        self.repo.save_wallets()
        subscription = Subscription(
            tracking,
            actor.username,
            plan.key,
            plan.months,
            plan.price,
            today,
            start.iso(),
            end.iso(),
            "member",
        )
        self.repo.subscriptions.append(subscription)
        self.repo.save_subscriptions()
        transaction = Transaction(
            Transaction.PAYMENT,
            plan.price,
            today,
            f"Subscription payment ({plan.title})",
            tracking,
        )
        self.repo.append_transaction(actor.username, transaction)
        return subscription

    @log_action("Register subscription")
    def register_subscription(self, actor, member_username, plan_key, amount=None) -> Subscription:
        require_role(actor, "manager")
        member = self.repo.find_user(str(member_username).strip())
        if member is None or member.role != "member":
            raise NotFoundError("Member not found.")
        plan = self.get_plan(plan_key)
        if amount is None or str(amount).strip() == "":
            amount = plan.price
        amount = validate_amount(amount)
        start, end = self._calculate_period(member.username, plan.months)
        subscription = Subscription(
            self.repo.new_tracking_code(),
            member.username,
            plan.key,
            plan.months,
            amount,
            JalaliDate.today().iso(),
            start.iso(),
            end.iso(),
            "manager",
        )
        self.repo.subscriptions.append(subscription)
        self.repo.save_subscriptions()
        return subscription

    def list_payments(self, actor) -> list[Subscription]:
        require_role(actor, "manager")
        return list(self.repo.subscriptions)


class ReportService:
    def __init__(self, repo: ClubRepository):
        self.repo = repo

    def overview(self, actor) -> dict:
        require_role(actor, "manager")
        active_members = sum(1 for _ in self.repo.iter_users(role="member", active_only=True))
        active_coaches = sum(1 for _ in self.repo.iter_users(role="coach", active_only=True))
        active_classes = sum(1 for item in self.repo.classes if item.active)
        total_income = sum(item.amount for item in self.repo.subscriptions)
        return {
            "active_members": active_members,
            "active_coaches": active_coaches,
            "active_classes": active_classes,
            "total_income": total_income,
        }

    def enrollments_per_class(self, actor) -> list[tuple[str, int]]:
        require_role(actor, "manager")
        rows = []
        for group_class in self.repo.classes:
            count = sum(
                1 for _ in self.repo.iter_class_enrollments(group_class.class_id, active_only=True)
            )
            rows.append((group_class.title, count))
        return sorted(rows, key=lambda item: (-item[1], item[0]))

    def income_by_plan(self, actor) -> list[tuple[str, int]]:
        require_role(actor, "manager")
        rows = []
        for plan in PLAN_OPTIONS:
            total = sum(
                item.amount for item in self.repo.subscriptions if item.plan_key == plan.key
            )
            if total:
                rows.append((plan.title, total))
        return rows

    def most_popular_class(self, actor) -> tuple[str, int] | None:
        rows = self.enrollments_per_class(actor)
        if not rows or rows[0][1] == 0:
            return None
        return rows[0]
