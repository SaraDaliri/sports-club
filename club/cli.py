from __future__ import annotations

from club.exceptions import ClubError, ValidationError
from club.validators import (
    DAYS,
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
    validate_text,
    validate_time,
    validate_username,
)

ROLE_LABELS = {"manager": "Manager", "coach": "Coach", "member": "Member"}
STATUS_LABELS = {"active": "Active", "expired": "Expired", "none": "No subscription"}


def print_table(headers, rows) -> None:
    if not rows:
        print("  No records found.")
        return
    table = [[str(cell) for cell in headers]]
    table += [[str(cell) for cell in row] for row in rows]
    widths = [max(len(row[index]) for row in table) for index in range(len(headers))]
    print("  " + " | ".join(table[0][index].ljust(widths[index]) for index in range(len(widths))))
    print("  " + "-+-".join("-" * width for width in widths))
    for row in table[1:]:
        print("  " + " | ".join(row[index].ljust(widths[index]) for index in range(len(widths))))


class Console:
    def read(self, label, validator=None, back=True, default=None, allow_empty=False, hint=""):
        suffix = ""
        if hint:
            suffix += f" ({hint})"
        if default is not None:
            suffix += f" [{default}]"
        if back:
            suffix += " (0=back)"
        while True:
            raw = input(f"{label}{suffix}: ").strip()
            if back and raw == "0":
                return None
            if raw == "":
                if default is not None:
                    raw = str(default)
                elif allow_empty:
                    return ""
                else:
                    print("  [!] This field is required.")
                    continue
            if validator is None:
                return raw
            try:
                return validator(raw)
            except ValidationError as exc:
                print(f"  [!] {exc}")

    def confirm(self, label, default=True):
        suffix = "[Y/n]" if default else "[y/N]"
        while True:
            raw = input(f"{label} {suffix}: ").strip().lower()
            if raw == "":
                return default
            if raw in ("y", "yes"):
                return True
            if raw in ("n", "no"):
                return False
            print("  [!] Please answer y or n.")

    def choice(self, title, options, back_label="Back"):
        print(f"\n{title}")
        for key, label in options:
            print(f"  {key}. {label}")
        if back_label is not None:
            print(f"  0. {back_label}")
        keys = {str(key) for key, _ in options}
        while True:
            raw = input("Select: ").strip()
            if back_label is not None and raw == "0":
                return None
            if raw in keys:
                return raw
            print("  [!] Invalid option. Please try again.")


class ClubCLI:
    def __init__(self, system):
        self.system = system
        self.console = Console()

    def run(self) -> None:
        while True:
            option = self.console.choice(
                "=== SPORTS CLUB MANAGEMENT ===",
                [
                    ("1", "Manager login"),
                    ("2", "Coach login"),
                    ("3", "Member login"),
                    ("4", "Exit"),
                ],
                back_label=None,
            )
            if option == "4":
                print("Goodbye.")
                return
            role = {"1": "manager", "2": "coach", "3": "member"}[option]
            user = self.login(role)
            if user is None:
                continue
            if role == "manager":
                self.manager_panel(user)
            elif role == "coach":
                self.coach_panel(user)
            else:
                self.member_panel(user)

    def login(self, role: str):
        while True:
            print(f"\n--- {ROLE_LABELS[role]} Login ---")
            username = self.console.read("Username")
            if username is None:
                return None
            password = self.console.read("Password")
            if password is None:
                return None
            try:
                return self.system.auth.login(username, password, role)
            except ClubError as exc:
                print(f"  [!] {exc}")
                if not self.console.confirm("Try again?"):
                    return None

    def manager_panel(self, actor) -> None:
        while True:
            option = self.console.choice(
                "=== Manager Panel ===",
                [
                    ("1", "Manage users"),
                    ("2", "Manage halls"),
                    ("3", "Manage classes"),
                    ("4", "Subscriptions and payments"),
                    ("5", "Reports"),
                ],
                back_label="Logout",
            )
            if option is None:
                return
            if option == "1":
                self.manage_users(actor)
            elif option == "2":
                self.manage_halls(actor)
            elif option == "3":
                self.manage_classes(actor)
            elif option == "4":
                self.manage_finance(actor)
            else:
                self.show_reports(actor)

    def manage_users(self, actor) -> None:
        while True:
            option = self.console.choice(
                "--- Manage Users ---",
                [
                    ("1", "Add user"),
                    ("2", "Edit user"),
                    ("3", "Activate / deactivate user"),
                    ("4", "View users"),
                ],
            )
            if option is None:
                return
            if option == "1":
                self.add_user(actor)
            elif option == "2":
                self.edit_user(actor)
            elif option == "3":
                self.toggle_user(actor)
            else:
                self.view_users(actor)

    def view_users(self, actor) -> None:
        users = self.system.users.list_users()
        rows = [
            (
                user.user_id,
                user.name,
                user.username,
                ROLE_LABELS.get(user.role, user.role),
                user.email,
                "Active" if user.active else "Inactive",
            )
            for user in users
        ]
        print()
        print_table(["ID", "Name", "Username", "Role", "Email", "Status"], rows)
        path = self.system.users.export_users(actor)
        print(f"  Users list exported to: {path}")

    def add_user(self, actor) -> None:
        print("\n--- Add User ---")
        role_option = self.console.choice("User role:", [("1", "Coach"), ("2", "Member")])
        if role_option is None:
            return
        role = "coach" if role_option == "1" else "member"
        name = self.console.read("Name", validate_name)
        if name is None:
            return
        username = self.console.read("Username", validate_username)
        if username is None:
            return
        password = self.console.read(
            "Password", validate_password, hint="letter + digit + @ or &"
        )
        if password is None:
            return
        email = self.console.read("Email", validate_email)
        if email is None:
            return
        active = self.console.confirm("Active account?", True)
        try:
            user = self.system.users.add_user(actor, role, name, username, password, email, active)
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        print(f"  User '{user.username}' ({ROLE_LABELS[user.role]}) created successfully.")

    def edit_user(self, actor) -> None:
        print("\n--- Edit User ---")
        username = self.console.read("Username to edit", hint="coach or member")
        if username is None:
            return
        try:
            user = self.system.users.get_user(username)
            if user.role == "manager":
                print("  [!] The manager account cannot be edited here.")
                return
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        print(f"  Editing {user.name} ({user.username}, {ROLE_LABELS[user.role]}). Leave blank to keep the current value.")
        name = self.console.read("Name", validate_name, default=user.name)
        if name is None:
            return
        password = self.console.read(
            "New password", validate_password, allow_empty=True, hint="blank keeps current"
        )
        if password is None:
            return
        email = self.console.read("Email", validate_email, default=user.email)
        if email is None:
            return
        active = self.console.confirm("Active account?", user.active)
        try:
            updated = self.system.users.edit_user(
                actor,
                user.username,
                name=name,
                password=password if password else None,
                email=email,
                active=active,
            )
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        print(f"  User '{updated.username}' updated successfully.")

    def toggle_user(self, actor) -> None:
        username = self.console.read("Username")
        if username is None:
            return
        try:
            user = self.system.users.toggle_user(actor, username)
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        state = "activated" if user.active else "deactivated"
        print(f"  User '{user.username}' has been {state}.")

    def manage_halls(self, actor) -> None:
        while True:
            option = self.console.choice(
                "--- Manage Halls ---",
                [
                    ("1", "Add hall"),
                    ("2", "Edit hall"),
                    ("3", "Activate / deactivate hall"),
                    ("4", "View halls"),
                ],
            )
            if option is None:
                return
            if option == "1":
                self.add_hall(actor)
            elif option == "2":
                self.edit_hall(actor)
            elif option == "3":
                self.toggle_hall(actor)
            else:
                self.view_halls()

    def view_halls(self) -> None:
        rows = [
            (
                hall.hall_id,
                hall.name,
                hall.capacity,
                ", ".join(hall.equipment),
                "Active" if hall.active else "Inactive",
            )
            for hall in self.system.halls.list_halls()
        ]
        print()
        print_table(["ID", "Name", "Capacity", "Equipment", "Status"], rows)

    def add_hall(self, actor) -> None:
        print("\n--- Add Hall ---")
        name = self.console.read("Hall name", lambda value: validate_text(value, "Hall name", 60))
        if name is None:
            return
        capacity = self.console.read("Capacity", validate_capacity)
        if capacity is None:
            return
        equipment = self.console.read(
            "Equipment", validate_equipment, hint="comma separated, e.g. Treadmill, Dumbbell"
        )
        if equipment is None:
            return
        active = self.console.confirm("Active hall?", True)
        try:
            hall = self.system.halls.add_hall(actor, name, capacity, equipment, active)
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        print(f"  Hall '{hall.name}' created successfully.")

    def edit_hall(self, actor) -> None:
        print("\n--- Edit Hall ---")
        self.view_halls()
        hall_id = self.console.read("Hall ID", lambda value: validate_positive_int(value, "Hall ID"))
        if hall_id is None:
            return
        try:
            hall = self.system.halls.get_hall(hall_id)
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        print(f"  Editing {hall.name}. Leave blank to keep the current value.")
        name = self.console.read(
            "Name", lambda value: validate_text(value, "Hall name", 60), default=hall.name
        )
        if name is None:
            return
        capacity = self.console.read("Capacity", validate_capacity, default=hall.capacity)
        if capacity is None:
            return
        equipment = self.console.read(
            "Equipment", validate_equipment, default=", ".join(hall.equipment)
        )
        if equipment is None:
            return
        try:
            updated = self.system.halls.edit_hall(
                actor, hall.hall_id, name=name, capacity=capacity, equipment=equipment
            )
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        print(f"  Hall '{updated.name}' updated successfully.")

    def toggle_hall(self, actor) -> None:
        self.view_halls()
        hall_id = self.console.read("Hall ID", lambda value: validate_positive_int(value, "Hall ID"))
        if hall_id is None:
            return
        try:
            hall = self.system.halls.toggle_hall(actor, hall_id)
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        state = "activated" if hall.active else "deactivated"
        print(f"  Hall '{hall.name}' has been {state}.")

    def manage_classes(self, actor) -> None:
        while True:
            option = self.console.choice(
                "--- Manage Classes ---",
                [
                    ("1", "Create class"),
                    ("2", "Edit class"),
                    ("3", "Activate / deactivate class"),
                    ("4", "View classes"),
                ],
            )
            if option is None:
                return
            if option == "1":
                self.create_class(actor)
            elif option == "2":
                self.edit_class(actor)
            elif option == "3":
                self.toggle_class(actor)
            else:
                self.view_classes()

    def view_classes(self) -> None:
        rows = []
        for group_class in self.system.classes.list_classes():
            coach = self.system.users.get_user(group_class.coach_username)
            hall = self.system.halls.get_hall(group_class.hall_id)
            rows.append(
                (
                    group_class.class_id,
                    group_class.title,
                    group_class.sport,
                    coach.name,
                    hall.name,
                    group_class.day,
                    group_class.time,
                    group_class.capacity,
                    self.system.classes.remaining_capacity(group_class.class_id),
                    "Active" if group_class.active else "Inactive",
                )
            )
        print()
        print_table(
            ["ID", "Title", "Sport", "Coach", "Hall", "Day", "Time", "Capacity", "Remaining", "Status"],
            rows,
        )

    def create_class(self, actor) -> None:
        print("\n--- Create Class ---")
        coaches = [user for user in self.system.users.list_users("coach") if user.active]
        if not coaches:
            print("  [!] No active coaches are available.")
            return
        halls = self.system.halls.list_halls(active_only=True)
        if not halls:
            print("  [!] No active halls are available.")
            return
        title = self.console.read("Class title", lambda value: validate_text(value, "Class title", 80))
        if title is None:
            return
        sport = self.console.read(
            "Sport type",
            lambda value: validate_text(value, "Sport type", 40),
            hint="e.g. Bodybuilding, Yoga, Fitness, CrossFit",
        )
        if sport is None:
            return
        coach_option = self.console.choice(
            "Select coach:", [(user.username, f"{user.name} ({user.username})") for user in coaches]
        )
        if coach_option is None:
            return
        hall_option = self.console.choice(
            "Select hall:", [(str(hall.hall_id), f"{hall.name} (capacity {hall.capacity})") for hall in halls]
        )
        if hall_option is None:
            return
        day_option = self.console.choice(
            "Select day:", [(str(index), day) for index, day in enumerate(DAYS, start=1)]
        )
        if day_option is None:
            return
        day = DAYS[int(day_option) - 1]
        time = self.console.read("Time", validate_time, hint="HH:MM, e.g. 18:30")
        if time is None:
            return
        capacity = self.console.read("Capacity", validate_capacity)
        if capacity is None:
            return
        try:
            group_class = self.system.classes.create_class(
                actor, title, sport, coach_option, int(hall_option), day, time, capacity
            )
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        print(f"  Class '{group_class.title}' created successfully.")

    def edit_class(self, actor) -> None:
        print("\n--- Edit Class ---")
        self.view_classes()
        class_id = self.console.read("Class ID", lambda value: validate_positive_int(value, "Class ID"))
        if class_id is None:
            return
        try:
            group_class = self.system.classes.get_class(class_id)
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        hall = self.system.halls.get_hall(group_class.hall_id)
        print(f"  Editing {group_class.title}. Leave fields blank to keep their current values.")
        title = self.console.read(
            "Title", lambda value: validate_text(value, "Class title", 80), default=group_class.title
        )
        if title is None:
            return
        sport = self.console.read(
            "Sport", lambda value: validate_text(value, "Sport type", 40), default=group_class.sport
        )
        if sport is None:
            return
        coach_username = self.console.read(
            "Coach username",
            validate_username,
            allow_empty=True,
            hint=f"current: {group_class.coach_username}, blank keeps",
        )
        if coach_username is None:
            return
        hall_id = self.console.read(
            "Hall ID",
            lambda value: validate_positive_int(value, "Hall ID"),
            allow_empty=True,
            hint=f"current: {hall.name} (#{hall.hall_id}), blank keeps",
        )
        if hall_id is None:
            return
        day = self.console.read(
            "Day", validate_day, allow_empty=True, hint=f"current: {group_class.day}, blank keeps"
        )
        if day is None:
            return
        time = self.console.read(
            "Time", validate_time, allow_empty=True, hint=f"current: {group_class.time}, blank keeps"
        )
        if time is None:
            return
        capacity = self.console.read("Capacity", validate_capacity, default=group_class.capacity)
        if capacity is None:
            return
        try:
            updated = self.system.classes.edit_class(
                actor,
                group_class.class_id,
                title=title,
                sport=sport,
                coach_username=coach_username if coach_username else None,
                hall_id=int(hall_id) if hall_id else None,
                day=day if day else None,
                time=time if time else None,
                capacity=capacity,
            )
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        print(f"  Class '{updated.title}' updated successfully.")

    def toggle_class(self, actor) -> None:
        self.view_classes()
        class_id = self.console.read("Class ID", lambda value: validate_positive_int(value, "Class ID"))
        if class_id is None:
            return
        try:
            group_class = self.system.classes.toggle_class(actor, class_id)
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        state = "activated" if group_class.active else "deactivated"
        print(f"  Class '{group_class.title}' has been {state}.")

    def manage_finance(self, actor) -> None:
        while True:
            option = self.console.choice(
                "--- Subscriptions and Payments ---",
                [
                    ("1", "Register subscription for a member"),
                    ("2", "View payments"),
                    ("3", "View members' subscription status"),
                ],
            )
            if option is None:
                return
            if option == "1":
                self.register_subscription(actor)
            elif option == "2":
                self.view_payments(actor)
            else:
                self.view_member_statuses()

    def register_subscription(self, actor) -> None:
        print("\n--- Register Subscription ---")
        members = self.system.users.list_users("member")
        if not members:
            print("  [!] No members are registered yet.")
            return
        print_table(
            ["Username", "Name", "Status"],
            [(member.username, member.name, "Active" if member.active else "Inactive") for member in members],
        )
        member_username = self.console.read("Member username")
        if member_username is None:
            return
        plans = self.system.finance.list_plans()
        plan_option = self.console.choice(
            "Subscription type:",
            [(str(index), f"{plan.title} - {plan.price:,} Toman") for index, plan in enumerate(plans, start=1)],
        )
        if plan_option is None:
            return
        plan = plans[int(plan_option) - 1]
        amount = self.console.read(
            "Amount (Toman)", validate_amount, default=plan.price, hint=f"blank uses plan price {plan.price:,}"
        )
        if amount is None:
            return
        try:
            subscription = self.system.finance.register_subscription(
                actor, member_username, plan.key, amount
            )
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        print(
            f"  Subscription registered for '{member_username}': {subscription.plan_title}, "
            f"{subscription.start_date} to {subscription.end_date}, amount {subscription.amount:,} Toman"
        )
        print(f"  Tracking code: {subscription.tracking_code}")

    def view_payments(self, actor) -> None:
        rows = []
        for payment in self.system.finance.list_payments(actor):
            try:
                member_name = self.system.users.get_user(payment.member_username).name
            except ClubError:
                member_name = payment.member_username
            rows.append(
                (
                    member_name,
                    payment.plan_title,
                    f"{payment.amount:,}",
                    payment.payment_date,
                    payment.start_date,
                    payment.end_date,
                    payment.tracking_code,
                )
            )
        print()
        print_table(
            ["Member", "Plan", "Amount", "Payment Date", "Start Date", "End Date", "Tracking"],
            rows,
        )

    def view_member_statuses(self) -> None:
        rows = []
        for member in self.system.users.list_users("member"):
            status, subscription = self.system.finance.subscription_status(member.username)
            rows.append(
                (
                    member.name,
                    member.username,
                    "Active" if member.active else "Inactive",
                    subscription.plan_title if subscription else "-",
                    subscription.start_date if subscription else "-",
                    subscription.end_date if subscription else "-",
                    STATUS_LABELS[status],
                )
            )
        print()
        print_table(
            ["Member", "Username", "Account", "Plan", "Start", "End", "Subscription"],
            rows,
        )

    def show_reports(self, actor) -> None:
        while True:
            option = self.console.choice(
                "--- Reports ---", [("1", "Overview"), ("2", "Advanced reports")]
            )
            if option is None:
                return
            try:
                if option == "1":
                    data = self.system.reports.overview(actor)
                    print()
                    print_table(
                        ["Report", "Value"],
                        [
                            ("Active members", data["active_members"]),
                            ("Active coaches", data["active_coaches"]),
                            ("Active classes", data["active_classes"]),
                            ("Total income (Toman)", f"{data['total_income']:,}"),
                        ],
                    )
                else:
                    print("\n  Enrollments per class:")
                    print_table(
                        ["Class", "Active Enrollments"],
                        self.system.reports.enrollments_per_class(actor),
                    )
                    print("\n  Income by subscription type:")
                    print_table(
                        ["Plan", "Income (Toman)"],
                        [(title, f"{total:,}") for title, total in self.system.reports.income_by_plan(actor)],
                    )
                    popular = self.system.reports.most_popular_class(actor)
                    if popular is None:
                        print("\n  Most popular class: No enrollments yet.")
                    else:
                        print(f"\n  Most popular class: {popular[0]} ({popular[1]} active enrollments)")
            except ClubError as exc:
                print(f"  [!] {exc}")

    def coach_panel(self, actor) -> None:
        while True:
            option = self.console.choice(
                "=== Coach Panel ===",
                [("1", "My classes"), ("2", "Training plans")],
                back_label="Logout",
            )
            if option is None:
                return
            if option == "1":
                self.coach_classes(actor)
            else:
                self.manage_training(actor)

    def coach_classes(self, actor) -> None:
        rows = []
        for group_class in self.system.classes.iter_coach_classes(actor.username):
            hall = self.system.halls.get_hall(group_class.hall_id)
            members = [member.name for member in self.system.classes.iter_class_members(group_class.class_id)]
            rows.append(
                (
                    group_class.class_id,
                    group_class.title,
                    group_class.sport,
                    group_class.day,
                    group_class.time,
                    hall.name,
                    group_class.capacity,
                    ", ".join(members) if members else "-",
                    "Active" if group_class.active else "Inactive",
                )
            )
        print()
        print_table(
            ["ID", "Title", "Sport", "Day", "Time", "Hall", "Capacity", "Enrolled Members", "Status"],
            rows,
        )

    def manage_training(self, actor) -> None:
        classes = list(self.system.classes.iter_coach_classes(actor.username))
        if not classes:
            print("  No classes are assigned to you.")
            return
        class_option = self.console.choice(
            "Select your class:",
            [
                (str(item.class_id), f"{item.title} ({item.sport}) - {item.day} {item.time}")
                for item in classes
            ],
        )
        if class_option is None:
            return
        class_id = int(class_option)
        members = list(self.system.classes.iter_class_members(class_id))
        if not members:
            print("  No active enrollments in this class.")
            return
        member_username = self.console.choice(
            "Select member:",
            [(member.username, f"{member.name} ({member.username})") for member in members],
        )
        if member_username is None:
            return
        group_class = self.system.classes.get_class(class_id)
        member = self.system.users.get_user(member_username)
        while True:
            print(f"\n--- Training Plan: {member.name} / {group_class.title} ---")
            plan = self.system.training.get_plan(actor, class_id, member_username)
            self.print_plan(plan)
            option = self.console.choice(
                "Plan actions:", [("1", "Add exercise"), ("2", "Edit exercise")]
            )
            if option is None:
                return
            if option == "1":
                self.add_exercise(actor, class_id, member_username)
            else:
                self.edit_exercise(actor, class_id, member_username)

    def print_plan(self, plan) -> None:
        if plan is None or not plan.exercises:
            print("  No exercises yet.")
            return
        rows = [
            (index, exercise.name, exercise.sets, exercise.reps, exercise.rest, exercise.description or "-")
            for index, exercise in enumerate(plan.exercises, start=1)
        ]
        print_table(["#", "Exercise", "Sets", "Reps", "Rest", "Description"], rows)

    def add_exercise(self, actor, class_id, member_username) -> None:
        print("\n--- Add Exercise ---")
        name = self.console.read(
            "Exercise name", lambda value: validate_text(value, "Exercise name", 80)
        )
        if name is None:
            return
        sets = self.console.read("Sets", lambda value: validate_positive_int(value, "Sets"))
        if sets is None:
            return
        reps = self.console.read("Reps", lambda value: validate_positive_int(value, "Reps"))
        if reps is None:
            return
        rest = self.console.read(
            "Rest time", lambda value: validate_text(value, "Rest time", 40), hint="e.g. 60 seconds"
        )
        if rest is None:
            return
        description = self.console.read("Description (optional)", allow_empty=True)
        if description is None:
            return
        try:
            exercise = self.system.training.add_exercise(
                actor, class_id, member_username, name, sets, reps, rest, description
            )
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        print(f"  Exercise '{exercise.name}' added successfully.")

    def edit_exercise(self, actor, class_id, member_username) -> None:
        plan = self.system.training.get_plan(actor, class_id, member_username)
        if plan is None or not plan.exercises:
            print("  No exercises to edit.")
            return
        number = self.console.read(
            "Exercise number", lambda value: validate_positive_int(value, "Exercise number")
        )
        if number is None:
            return
        if not 1 <= number <= len(plan.exercises):
            print("  [!] Exercise not found.")
            return
        current = plan.exercises[number - 1]
        name = self.console.read(
            "Name", lambda value: validate_text(value, "Exercise name", 80), default=current.name
        )
        if name is None:
            return
        sets = self.console.read(
            "Sets", lambda value: validate_positive_int(value, "Sets"), default=current.sets
        )
        if sets is None:
            return
        reps = self.console.read(
            "Reps", lambda value: validate_positive_int(value, "Reps"), default=current.reps
        )
        if reps is None:
            return
        rest = self.console.read(
            "Rest time", lambda value: validate_text(value, "Rest time", 40), default=current.rest
        )
        if rest is None:
            return
        description = self.console.read(
            "Description", validate_optional_text, default=current.description
        )
        if description is None:
            return
        try:
            updated = self.system.training.edit_exercise(
                actor, class_id, member_username, number, name, sets, reps, rest, description
            )
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        print(f"  Exercise '{updated.name}' updated successfully.")

    def member_panel(self, actor) -> None:
        while True:
            option = self.console.choice(
                "=== Member Panel ===",
                [
                    ("1", "Profile and subscription status"),
                    ("2", "Wallet"),
                    ("3", "Classes"),
                    ("4", "Training plan"),
                ],
                back_label="Logout",
            )
            if option is None:
                return
            if option == "1":
                self.member_profile(actor)
            elif option == "2":
                self.member_wallet(actor)
            elif option == "3":
                self.member_classes(actor)
            else:
                self.member_training(actor)

    def member_profile(self, actor) -> None:
        status, subscription = self.system.finance.subscription_status(actor.username)
        rows = [
            ("Name", actor.name),
            ("Username", actor.username),
            ("Email", actor.email),
            ("Account status", "Active" if actor.active else "Inactive"),
            ("Subscription type", subscription.plan_title if subscription else "-"),
            ("Start date", subscription.start_date if subscription else "-"),
            ("End date", subscription.end_date if subscription else "-"),
            ("Subscription status", STATUS_LABELS[status]),
        ]
        print()
        print_table(["Field", "Value"], rows)

    def member_wallet(self, actor) -> None:
        while True:
            option = self.console.choice(
                "--- Wallet ---",
                [
                    ("1", "View balance"),
                    ("2", "Charge wallet"),
                    ("3", "View transactions"),
                    ("4", "Pay / renew subscription"),
                ],
            )
            if option is None:
                return
            if option == "1":
                print(f"  Current balance: {self.system.finance.wallet_balance(actor):,} Toman")
            elif option == "2":
                self.charge_wallet(actor)
            elif option == "3":
                self.view_transactions(actor)
            else:
                self.pay_subscription(actor)

    def charge_wallet(self, actor) -> None:
        print("\n--- Charge Wallet ---")
        amount = self.console.read("Amount (Toman)", validate_amount)
        if amount is None:
            return
        card = self.console.read("Card number", validate_card_number, hint="16 digits")
        if card is None:
            return
        exp_month = self.console.read("Expiration month", validate_exp_month, hint="1-12")
        if exp_month is None:
            return
        exp_year = self.console.read("Expiration year", validate_exp_year, hint="1403-1408")
        if exp_year is None:
            return
        password = self.console.read("Card password", validate_card_password, hint="6 digits")
        if password is None:
            return
        cvv2 = self.console.read("CVV2", validate_cvv2, hint="3 digits")
        if cvv2 is None:
            return
        try:
            transaction = self.system.finance.charge_wallet(
                actor, amount, card, exp_month, exp_year, password, cvv2
            )
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        print(f"  Wallet charged successfully. Tracking code: {transaction.tracking_code}")
        print(f"  New balance: {self.system.finance.wallet_balance(actor):,} Toman")

    def view_transactions(self, actor) -> None:
        rows = [
            (
                transaction.tx_type,
                f"{transaction.amount:,}",
                transaction.date,
                transaction.description,
                transaction.tracking_code,
            )
            for transaction in self.system.finance.transactions(actor)
        ]
        print()
        print_table(["Type", "Amount", "Date", "Description", "Tracking"], rows)

    def pay_subscription(self, actor) -> None:
        plans = self.system.finance.list_plans()
        balance = self.system.finance.wallet_balance(actor)
        print(f"\n--- Pay / Renew Subscription ---\n  Wallet balance: {balance:,} Toman")
        plan_option = self.console.choice(
            "Select subscription:",
            [
                (str(index), f"{plan.title} - {plan.price:,} Toman")
                for index, plan in enumerate(plans, start=1)
            ],
            back_label="Cancel",
        )
        if plan_option is None:
            return
        plan = plans[int(plan_option) - 1]
        try:
            subscription = self.system.finance.purchase_subscription(actor, plan.key)
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        print(
            f"  Subscription activated: {subscription.plan_title} "
            f"({subscription.start_date} to {subscription.end_date})"
        )
        print(
            f"  Tracking code: {subscription.tracking_code} | "
            f"New balance: {self.system.finance.wallet_balance(actor):,} Toman"
        )

    def member_classes(self, actor) -> None:
        while True:
            option = self.console.choice(
                "--- Classes ---",
                [
                    ("1", "View available classes"),
                    ("2", "Enroll in a class"),
                    ("3", "My enrollments and cancel"),
                ],
            )
            if option is None:
                return
            if option == "1":
                self.view_available_classes()
            elif option == "2":
                self.enroll_in_class(actor)
            else:
                self.manage_member_enrollments(actor)

    def view_available_classes(self) -> None:
        rows = []
        for group_class in self.system.classes.list_classes(active_only=True):
            coach = self.system.users.get_user(group_class.coach_username)
            hall = self.system.halls.get_hall(group_class.hall_id)
            remaining = self.system.classes.remaining_capacity(group_class.class_id)
            rows.append(
                (
                    group_class.class_id,
                    group_class.title,
                    group_class.sport,
                    coach.name,
                    hall.name,
                    group_class.day,
                    group_class.time,
                    group_class.capacity,
                    remaining,
                    "Full" if remaining == 0 else "Open",
                )
            )
        print()
        print_table(
            ["ID", "Title", "Sport", "Coach", "Hall", "Day", "Time", "Capacity", "Remaining", "Status"],
            rows,
        )

    def enroll_in_class(self, actor) -> None:
        print("\n--- Enroll in a Class ---")
        self.view_available_classes()
        class_id = self.console.read("Class ID", lambda value: validate_positive_int(value, "Class ID"))
        if class_id is None:
            return
        try:
            enrollment = self.system.enrollments.enroll(actor, class_id)
            group_class = self.system.classes.get_class(class_id)
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        print(
            f"  Enrolled in '{group_class.title}' on {enrollment.date}. "
            f"Tracking code: {enrollment.tracking_code}"
        )

    def manage_member_enrollments(self, actor) -> None:
        rows = []
        active_ids = []
        for enrollment in self.system.enrollments.iter_member_enrollments(actor.username):
            group_class = self.system.classes.get_class(enrollment.class_id)
            rows.append(
                (
                    enrollment.enrollment_id,
                    group_class.title,
                    enrollment.date,
                    "Active" if enrollment.active else "Inactive",
                    enrollment.tracking_code,
                )
            )
            if enrollment.active:
                active_ids.append(enrollment.enrollment_id)
        print()
        print_table(["ID", "Class", "Date", "Status", "Tracking"], rows)
        if not active_ids:
            return
        value = self.console.read(
            "Enrollment ID to cancel", lambda raw: validate_positive_int(raw, "Enrollment ID")
        )
        if value is None:
            return
        try:
            enrollment = self.system.enrollments.cancel(actor, value)
        except ClubError as exc:
            print(f"  [!] {exc}")
            return
        print(f"  Enrollment #{enrollment.enrollment_id} cancelled. The record was kept as inactive.")

    def member_training(self, actor) -> None:
        plans = self.system.training.member_plans(actor)
        if not plans:
            print("  No training plans have been assigned to you yet.")
            return
        for group_class, plan in plans:
            print(
                f"\n--- {group_class.title} ({group_class.sport}) - "
                f"{group_class.day} {group_class.time} ---"
            )
            self.print_plan(plan)
