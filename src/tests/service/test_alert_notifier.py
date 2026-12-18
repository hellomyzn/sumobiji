from service.alert_notifier import AlertNotifier, build_run_url


class FakeDiscordNotifier:
    def __init__(self) -> None:
        self.sent: list[tuple[str, dict]] = []

    def send(self, webhook_url: str, payload: dict) -> None:
        self.sent.append((webhook_url, payload))


def _notifier() -> tuple[AlertNotifier, FakeDiscordNotifier]:
    discord_notifier = FakeDiscordNotifier()
    alert_notifier = AlertNotifier(
        discord_notifier=discord_notifier,
        webhook_url="https://example.com/webhook",
        run_label="daily",
        run_at_display="2026-12-18 09:00",
        run_url="https://github.com/x/y/actions/runs/1",
    )
    return alert_notifier, discord_notifier


def test_notify_run_started_sends_message():
    alert_notifier, discord_notifier = _notifier()

    alert_notifier.notify_run_started()

    assert len(discord_notifier.sent) == 1
    content = discord_notifier.sent[0][1]["content"]
    assert "実行開始" in content
    assert "daily" in content


def test_notify_retry_increments_count_and_sends_message():
    alert_notifier, discord_notifier = _notifier()

    alert_notifier.notify_retry(
        source="analyzer_service", attempt=1, max_attempts=3, error="503 overloaded", wait_seconds=1.0
    )

    assert alert_notifier.retry_count == 1
    content = discord_notifier.sent[0][1]["content"]
    assert "リトライ" in content
    assert "analyzer_service" in content
    assert "503" in content


def test_notify_retry_succeeded_sends_message():
    alert_notifier, discord_notifier = _notifier()

    alert_notifier.notify_retry_succeeded(source="analyzer_service", attempt=2)

    content = discord_notifier.sent[0][1]["content"]
    assert "成功" in content
    assert "ドラフトアイデア生成" in content
    assert "analyzer_service" in content


def test_notify_step_failed_includes_run_url():
    alert_notifier, discord_notifier = _notifier()

    alert_notifier.notify_step_failed(source="analyzer_service", error="boom")

    content = discord_notifier.sent[0][1]["content"]
    assert "ドラフトアイデア生成" in content
    assert "analyzer_service" in content
    assert "boom" in content
    assert "https://github.com/x/y/actions/runs/1" in content


def test_notify_run_crashed_includes_run_url():
    alert_notifier, discord_notifier = _notifier()

    alert_notifier.notify_run_crashed(error="ValueError: boom")

    content = discord_notifier.sent[0][1]["content"]
    assert "異常終了" in content
    assert "ValueError: boom" in content


def test_notify_daily_summary_includes_retry_count():
    alert_notifier, discord_notifier = _notifier()
    alert_notifier.retry_count = 2

    alert_notifier.notify_daily_summary(
        post_count=10, idea_count=3, pursue_count=1, warning_keyword_count=2
    )

    content = discord_notifier.sent[0][1]["content"]
    assert "10件" in content
    assert "リトライ発生回数: 2回" in content


def test_notify_weekly_summary_shows_action_required_label_and_issue_url():
    alert_notifier, discord_notifier = _notifier()

    alert_notifier.notify_weekly_summary(
        action_required=True, remove_count=3, issue_url="https://github.com/x/y/issues/1"
    )

    content = discord_notifier.sent[0][1]["content"]
    assert "要対応" in content
    assert "https://github.com/x/y/issues/1" in content


def test_notify_weekly_summary_no_action_required():
    alert_notifier, discord_notifier = _notifier()

    alert_notifier.notify_weekly_summary(action_required=False, remove_count=0, issue_url=None)

    content = discord_notifier.sent[0][1]["content"]
    assert "対応不要" in content
    assert "なし" in content


def test_build_run_url_returns_local_when_missing_parts():
    assert build_run_url(server_url="", repository="x/y", run_id="1") == "ローカル実行"
    assert build_run_url(server_url="https://github.com", repository="", run_id="1") == "ローカル実行"
    assert build_run_url(server_url="https://github.com", repository="x/y", run_id="") == "ローカル実行"


def test_build_run_url_builds_url_when_all_parts_present():
    url = build_run_url(server_url="https://github.com", repository="x/y", run_id="42")
    assert url == "https://github.com/x/y/actions/runs/42"
