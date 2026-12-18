import time
from typing import Callable, TypeVar

from google.genai import errors, types

from service.alert_notifier import AlertNotifier

MAX_ATTEMPTS = 3
RETRYABLE_CODES_BELOW_500 = {408, 429}
INITIAL_BACKOFF_SECONDS = 30.0
BACKOFF_MULTIPLIER = 2.0

GEMINI_HTTP_OPTIONS = types.HttpOptions(timeout=120_000)

T = TypeVar("T")


def call_with_retry(fn: Callable[[], T], *, source: str, alert_notifier: AlertNotifier) -> T:
    attempt = 1
    wait_seconds = INITIAL_BACKOFF_SECONDS
    while True:
        try:
            result = fn()
            if attempt > 1:
                alert_notifier.notify_retry_succeeded(source=source, attempt=attempt)
            return result
        except errors.APIError as error:
            retryable = error.code in RETRYABLE_CODES_BELOW_500 or error.code >= 500
            if not retryable or attempt >= MAX_ATTEMPTS:
                raise
            alert_notifier.notify_retry(
                source=source,
                attempt=attempt,
                max_attempts=MAX_ATTEMPTS,
                error=f"{error.code} {error.message}",
                wait_seconds=wait_seconds,
            )
            time.sleep(wait_seconds)
            attempt += 1
            wait_seconds *= BACKOFF_MULTIPLIER
