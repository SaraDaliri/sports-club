from Bank import API
from club.seed import ensure_seed
from club.services import (
    AuthService,
    ClassService,
    EnrollmentService,
    FinanceService,
    HallService,
    ReportService,
    TrainingService,
    UserService,
)
from club.storage import ClubRepository, JsonStorage


class ClubSystem:
    def __init__(self, data_dir="data", bank_api=None):
        self.storage = JsonStorage(data_dir)
        self.repo = ClubRepository(self.storage)
        ensure_seed(self.repo)
        self.auth = AuthService(self.repo)
        self.users = UserService(self.repo)
        self.halls = HallService(self.repo)
        self.classes = ClassService(self.repo)
        self.finance = FinanceService(self.repo, bank_api or API())
        self.enrollments = EnrollmentService(self.repo, self.finance)
        self.training = TrainingService(self.repo)
        self.reports = ReportService(self.repo)
