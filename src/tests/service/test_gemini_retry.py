import pytest
from google.genai import errors

from service.gemini_retry import MAX_ATTEMPTS, call_with_retry


def _api_error(code: int, message: str = "error") -> errors.APIError:
    return errors.APIError(code=code, response_json={"message": message})


def test_call_with_retry_returns_result_on_first_success(alert_notifier):
    result = call_with_retry(lambda: "ok", source="test", alert_notifier=alert_notifier)

    assert result == "ok"
    assert alert_notifier.retry_count == 0


def test_call_with_retry_retries_on_503_then_succeeds(alert_notifier, mocker):
    mocker.patch("service.gemini_retry.time.sleep")
    calls = {"count": 0}

    def flaky() -> str:
        calls["count"] += 1
        if calls["count"] < 2:
            raise _api_error(503, "overloaded")
        return "ok"

    result = call_with_retry(flaky, source="test", alert_notifier=alert_notifier)

    assert result == "ok"
    assert calls["count"] == 2
    assert alert_notifier.retry_count == 1
    assert alert_notifier.retries[0]["source"] == "test"
    assert alert_notifier.retries[0]["attempt"] == 1
    assert len(alert_notifier.retry_successes) == 1
    assert alert_notifier.retry_successes[0]["attempt"] == 2


def test_call_with_retry_does_not_notify_success_when_first_attempt_succeeds(alert_notifier):
    call_with_retry(lambda: "ok", source="test", alert_notifier=alert_notifier)

    assert alert_notifier.retry_successes == []


def test_call_with_retry_raises_immediately_on_non_retryable_code(alert_notifier, mocker):
    sleep_mock = mocker.patch("service.gemini_retry.time.sleep")

    def always_fails() -> str:
        raise _api_error(400, "bad request")

    with pytest.raises(errors.APIError):
        call_with_retry(always_fails, source="test", alert_notifier=alert_notifier)

    sleep_mock.assert_not_called()
    assert alert_notifier.retry_count == 0


def test_call_with_retry_raises_after_exhausting_max_attempts(alert_notifier, mocker):
    mocker.patch("service.gemini_retry.time.sleep")

    def always_503() -> str:
        raise _api_error(503, "overloaded")

    with pytest.raises(errors.APIError):
        call_with_retry(always_503, source="test", alert_notifier=alert_notifier)

    assert alert_notifier.retry_count == MAX_ATTEMPTS - 1
