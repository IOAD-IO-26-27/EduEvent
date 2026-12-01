from typing import Callable


class RetryPolicy:
    def __init__(self, max_attempts: int = 3, delay_seconds: float = 2.0):
        self.max_attempts = max_attempts
        self.delay_seconds = delay_seconds

    def execute(self, operation: Callable[[], None]) -> None:
        pass
