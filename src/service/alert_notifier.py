from config import alert_messages
from notifier.discord_notifier import DiscordSender


def build_run_url(*, server_url: str, repository: str, run_id: str) -> str:
    if server_url and repository and run_id:
        return f"{server_url}/{repository}/actions/runs/{run_id}"
    return "ローカル実行"


class AlertNotifier:
    def __init__(
        self,
        discord_notifier: DiscordSender,
        webhook_url: str,
        run_label: str,
        run_at_display: str,
        run_url: str,
    ) -> None:
        self._discord_notifier = discord_notifier
        self._webhook_url = webhook_url
        self._run_label = run_label
        self._run_at_display = run_at_display
        self._run_url = run_url
        self.retry_count = 0

    def notify_run_started(self) -> None:
        content = alert_messages.RUN_STARTED.format(
            run_label=self._run_label, run_at=self._run_at_display
        )
        self._send(content)

    def notify_retry(
        self, *, source: str, attempt: int, max_attempts: int, error: str, wait_seconds: float
    ) -> None:
        self.retry_count += 1
        content = alert_messages.RETRY_OCCURRED.format(
            process_label=alert_messages.process_label(source),
            source=source,
            attempt=attempt,
            max_attempts=max_attempts,
            error=error,
            wait_seconds=wait_seconds,
        )
        self._send(content)

    def notify_retry_succeeded(self, *, source: str, attempt: int) -> None:
        content = alert_messages.RETRY_SUCCEEDED.format(
            process_label=alert_messages.process_label(source),
            source=source,
            attempt=attempt,
        )
        self._send(content)

    def notify_step_failed(self, *, source: str, error: str) -> None:
        content = alert_messages.STEP_FAILED.format(
            process_label=alert_messages.process_label(source),
            source=source,
            run_label=self._run_label,
            run_at=self._run_at_display,
            error=error,
            run_url=self._run_url,
        )
        self._send(content)

    def notify_run_crashed(self, *, error: str) -> None:
        content = alert_messages.RUN_CRASHED.format(
            run_label=self._run_label,
            run_at=self._run_at_display,
            error=error,
            run_url=self._run_url,
        )
        self._send(content)

    def notify_daily_summary(
        self, *, post_count: int, idea_count: int, pursue_count: int, warning_keyword_count: int
    ) -> None:
        content = alert_messages.RUN_SUMMARY_DAILY.format(
            run_label=self._run_label,
            run_at=self._run_at_display,
            post_count=post_count,
            idea_count=idea_count,
            pursue_count=pursue_count,
            warning_keyword_count=warning_keyword_count,
            retry_count=self.retry_count,
        )
        self._send(content)

    def notify_weekly_summary(
        self, *, action_required: bool, remove_count: int, issue_url: str | None
    ) -> None:
        content = alert_messages.RUN_SUMMARY_WEEKLY.format(
            run_label=self._run_label,
            run_at=self._run_at_display,
            action_required_label="要対応" if action_required else "対応不要",
            remove_count=remove_count,
            issue_url=issue_url or "なし",
            retry_count=self.retry_count,
        )
        self._send(content)

    def _send(self, content: str) -> None:
        self._discord_notifier.send(self._webhook_url, {"content": content})
