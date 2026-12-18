import pytest


class FakeAlertNotifier:
    def __init__(self) -> None:
        self.retry_count = 0
        self.retries: list[dict] = []
        self.retry_successes: list[dict] = []
        self.step_failures: list[dict] = []
        self.run_started = False
        self.crashes: list[str] = []
        self.daily_summaries: list[dict] = []
        self.weekly_summaries: list[dict] = []

    def notify_run_started(self) -> None:
        self.run_started = True

    def notify_retry(self, **kwargs) -> None:
        self.retry_count += 1
        self.retries.append(kwargs)

    def notify_retry_succeeded(self, **kwargs) -> None:
        self.retry_successes.append(kwargs)

    def notify_step_failed(self, **kwargs) -> None:
        self.step_failures.append(kwargs)

    def notify_run_crashed(self, *, error: str) -> None:
        self.crashes.append(error)

    def notify_daily_summary(self, **kwargs) -> None:
        self.daily_summaries.append(kwargs)

    def notify_weekly_summary(self, **kwargs) -> None:
        self.weekly_summaries.append(kwargs)


@pytest.fixture
def alert_notifier() -> FakeAlertNotifier:
    return FakeAlertNotifier()
