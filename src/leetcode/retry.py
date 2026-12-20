import functools
import logging
import time
from collections.abc import Callable

logger = logging.getLogger(__name__)


def retry(
    attempts: int = 3,
    base_delay: float = 1.0,
    should_retry: Callable[[Exception], bool] = lambda e: True,
) -> Callable:
    """Retry a call on transient errors, doubling the delay between attempts.

    The last exception propagates unchanged. An exception that `should_retry` rejects propagates at once.
    """

    def decorator(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            delay = base_delay
            for attempt in range(1, attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except Exception as e:
                    if attempt == attempts or not should_retry(e):
                        raise
                    logger.warning("attempt %d of %s failed (%s); retrying in %.1fs", attempt, fn.__name__, e, delay)
                    time.sleep(delay)
                    delay *= 2

        return wrapper

    return decorator
