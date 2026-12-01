import logging
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Callable

logger = logging.getLogger(__name__)

executor = ThreadPoolExecutor(max_workers=4)


def run_in_background(func: Callable, *args) -> None:
    future = executor.submit(func, *args)
    future.add_done_callback(_log_result)


def _log_result(future: Future) -> None:
    error = future.exception()
    if error is not None:
        logger.error("Background task failed: %s", error)
