import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Callable

logger = logging.getLogger(__name__)

executor = ThreadPoolExecutor(max_workers=4)


def run_in_background(func: Callable, *args) -> None:
    executor.submit(_run_and_log_errors, func, *args)


def _run_and_log_errors(func: Callable, *args) -> None:
    try:
        func(*args)
    except Exception as error:
        logger.error("Background task failed: %s", error)
