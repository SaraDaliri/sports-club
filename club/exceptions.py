class ClubError(Exception):
    pass


class ValidationError(ClubError):
    pass


class NotFoundError(ClubError):
    pass


class AuthenticationError(ClubError):
    pass


class PermissionDeniedError(ClubError):
    pass


class PaymentError(ClubError):
    pass
