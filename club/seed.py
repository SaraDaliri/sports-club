from club.dates import JalaliDate
from club.models import (
    Coach,
    Enrollment,
    Exercise,
    GroupClass,
    Hall,
    Manager,
    Member,
    Subscription,
    TrainingPlan,
    Transaction,
    User,
    Wallet,
)


def ensure_seed(repo) -> bool:
    if repo.users:
        return False
    today = JalaliDate.today()
    repo.users = [
        Manager(1, "Club Manager", "admin", User.hash_password("Admin@123"), "admin@club.com", True),
        Coach(2, "Ali Rezaei", "coach_ali", User.hash_password("Coach@123"), "ali.coach@club.com", True),
        Coach(3, "Sara Mohammadi", "coach_sara", User.hash_password("Coach@456"), "sara.coach@club.com", True),
        Member(4, "Reza Karimi", "reza", User.hash_password("Member@123"), "reza@club.com", True),
        Member(5, "Mina Ahmadi", "mina", User.hash_password("Member@456"), "mina@club.com", True),
        Member(6, "Omid Hosseini", "omid", User.hash_password("Member@789"), "omid@club.com", False),
    ]
    repo.halls = [
        Hall(1, "Fitness Hall", 30, ["Treadmill", "Dumbbell", "Bike"], True),
        Hall(2, "Yoga Studio", 15, ["Yoga Mat", "Ball"], True),
        Hall(3, "Old Hall", 10, ["Rope"], False),
    ]
    repo.classes = [
        GroupClass(1, "Morning Yoga", "Yoga", "coach_sara", 2, "Saturday", "08:00", 10, True),
        GroupClass(2, "General Fitness", "Fitness", "coach_ali", 1, "Sunday", "18:00", 15, True),
        GroupClass(3, "CrossFit Basics", "CrossFit", "coach_ali", 1, "Monday", "19:00", 12, False),
    ]

    reza_start = today.add_months(-1)
    mina_start = today.add_months(-5)
    repo.subscriptions = [
        Subscription(
            "7100000001",
            "reza",
            "3m",
            3,
            1_350_000,
            reza_start.iso(),
            reza_start.iso(),
            reza_start.add_months(3).iso(),
            "member",
        ),
        Subscription(
            "7100000002",
            "mina",
            "3m",
            3,
            1_350_000,
            mina_start.iso(),
            mina_start.iso(),
            mina_start.add_months(3).iso(),
            "manager",
        ),
    ]
    repo.wallets = {
        "reza": Wallet("reza", 1_200_000),
        "mina": Wallet("mina", 300_000),
        "omid": Wallet("omid", 0),
    }
    repo.enrollments = [
        Enrollment(1, 1, "reza", today.add_days(-5).iso(), True, "7200000001"),
        Enrollment(2, 1, "mina", today.add_days(-3).iso(), True, "7200000002"),
        Enrollment(3, 2, "reza", today.add_days(-4).iso(), True, "7200000003"),
    ]
    repo.plans = [
        TrainingPlan(
            1,
            "reza",
            [
                Exercise("Mountain Pose", 3, 10, "30 seconds", "Stand tall and breathe slowly"),
                Exercise("Warrior II", 3, 8, "45 seconds", "Hold each side"),
            ],
        ),
        TrainingPlan(
            2,
            "reza",
            [Exercise("Push Ups", 3, 12, "60 seconds", "Keep your back straight")],
        ),
        TrainingPlan(
            1,
            "mina",
            [Exercise("Child Pose", 3, 10, "30 seconds", "Relax your shoulders")],
        ),
    ]

    repo.save_users()
    repo.save_halls()
    repo.save_classes()
    repo.save_subscriptions()
    repo.save_wallets()
    repo.save_enrollments()
    repo.save_plans()

    repo.append_transaction(
        "reza",
        Transaction(
            Transaction.CHARGE,
            2_550_000,
            reza_start.iso(),
            "Initial wallet charge",
            "BANK-7100000000",
        ),
    )
    repo.append_transaction(
        "reza",
        Transaction(
            Transaction.PAYMENT,
            1_350_000,
            reza_start.iso(),
            "Subscription payment (3 Months)",
            "7100000001",
        ),
    )
    return True
