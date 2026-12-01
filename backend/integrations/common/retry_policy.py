import logging
import time
from typing import Callable

from integrations.common.errors import TransientError

logger = logging.getLogger(__name__)


class RetryPolicy:
    def __init__(self, max_attempts: int = 3, delay_seconds: float = 2.0):
        self.max_attempts = max_attempts
        self.delay_seconds = delay_seconds

    def execute(self, operation: Callable[[], None]) -> None:
        for attempt in range(1, self.max_attempts + 1):
            try:
                operation()
                return
            except TransientError as error:
                logger.warning(
                    "Attempt %s/%s failed: %s", attempt, self.max_attempts, error
                )
                if attempt == self.max_attempts:
                    raise
                time.sleep(self.delay_seconds)
