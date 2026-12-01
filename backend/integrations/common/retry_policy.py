import logging
import time
from typing import Callable

from integrations.common.errors import TransientError

logger = logging.getLogger(__name__)


class RetryPolicy:
    def __init__(self, maxAttempts: int = 3, delaySeconds: float = 2.0):
        self.maxAttempts = maxAttempts
        self.delaySeconds = delaySeconds

    def execute(self, operation: Callable, *args) -> None:
        attempt = 1
        while True:
            try:
                operation(*args)
                return
            except TransientError as error:
                logger.warning(
                    "Attempt %s/%s failed: %s", attempt, self.maxAttempts, error
                )
                if attempt >= self.maxAttempts:
                    raise
                attempt += 1
                time.sleep(self.delaySeconds)
