import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Callable

logger = logging.getLogger(__name__)

executor = ThreadPoolExecutor(max_workers=4)


def runInBackground(func: Callable, *args) -> None:
    executor.submit(_runAndLogErrors, func, *args)


def _runAndLogErrors(func: Callable, *args) -> None:
    try:
        func(*args)
    except Exception as error:
        logger.error("Background task failed: %s", error)
