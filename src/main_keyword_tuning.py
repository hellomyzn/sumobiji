import logging
from datetime import datetime

from config.settings import JST, KeywordTuningSettings
from controller.keyword_tuning_controller import KeywordTuningController
from notifier.discord_notifier import DiscordNotifier
from repository.github_issue_repository import GithubIssueRepository
from repository.keyword_score_repository import KeywordScoreRepository
from service.alert_notifier import AlertNotifier, build_run_url
from service.keyword_tuning_service import KeywordTuningService
from service.notify_service import NotifyService

logging.basicConfig(level=logging.INFO)


def main() -> None:
    settings = KeywordTuningSettings.from_env()

    discord_notifier = DiscordNotifier()
    run_url = build_run_url(
        server_url=settings.github_server_url,
        repository=settings.github_repository,
        run_id=settings.github_run_id,
    )
    alert_notifier = AlertNotifier(
        discord_notifier=discord_notifier,
        webhook_url=settings.discord_alert_webhook_url,
        run_label="weekly",
        run_at_display=datetime.now(JST).strftime("%Y-%m-%d %H:%M"),
        run_url=run_url,
    )

    keyword_score_repository = KeywordScoreRepository(settings.footprints_dir)
    keyword_tuning_service = KeywordTuningService(
        settings.gemini_api_key, settings.gemini_model, alert_notifier
    )
    github_issue_repository = GithubIssueRepository(settings.github_token, settings.github_repository)
    notify_service = NotifyService()

    controller = KeywordTuningController(
        keyword_score_repository=keyword_score_repository,
        keyword_tuning_service=keyword_tuning_service,
        github_issue_repository=github_issue_repository,
        notify_service=notify_service,
        discord_notifier=discord_notifier,
        alert_notifier=alert_notifier,
        discord_keyword_webhook_url=settings.discord_keyword_webhook_url,
    )
    controller.run()


if __name__ == "__main__":
    main()
