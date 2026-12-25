from functools import wraps


def log_action(label: str):
    def decorator(func):
        @wraps(func)
        def wrapper(self, actor, *args, **kwargs):
            result = func(self, actor, *args, **kwargs)
            username = getattr(actor, "username", "system")
            self.repo.add_log(username, label)
            return result

        return wrapper

    return decorator
