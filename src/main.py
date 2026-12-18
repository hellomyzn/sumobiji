import logging
from datetime import datetime

from config.settings import JST, Settings
from controller.daily_controller import DailyController
from notifier.discord_notifier import DiscordNotifier
from repository.bluesky_repository import BlueskyRepository
from repository.hackernews_repository import HackernewsRepository
from repository.idea_archive_repository import IdeaArchiveRepository
from repository.keyword_score_repository import KeywordScoreRepository
from repository.raw_archive_repository import RawArchiveRepository
from repository.review_archive_repository import ReviewArchiveRepository
from repository.seen_post_repository import SeenPostRepository
from repository.source_repository import SourceRepository
from service.alert_notifier import AlertNotifier, build_run_url
from service.analyzer_service import AnalyzerService
from service.collector_service import CollectorService
from service.keyword_analysis_service import KeywordAnalysisService
from service.notify_service import NotifyService
from service.review_service import ReviewService

logging.basicConfig(level=logging.INFO)


def main() -> None:
    settings = Settings.from_env()

    seen_post_repository = SeenPostRepository(settings.footprints_dir)
    raw_archive_repository = RawArchiveRepository(settings.footprints_dir)
    idea_archive_repository = IdeaArchiveRepository(settings.footprints_dir)
    review_archive_repository = ReviewArchiveRepository(settings.footprints_dir)
    keyword_score_repository = KeywordScoreRepository(settings.footprints_dir)

    discord_notifier = DiscordNotifier()
    run_url = build_run_url(
        server_url=settings.github_server_url,
        repository=settings.github_repository,
        run_id=settings.github_run_id,
    )
    alert_notifier = AlertNotifier(
        discord_notifier=discord_notifier,
        webhook_url=settings.discord_alert_webhook_url,
        run_label="daily",
        run_at_display=datetime.now(JST).strftime("%Y-%m-%d %H:%M"),
        run_url=run_url,
    )

    repositories: list[SourceRepository] = [
        HackernewsRepository(),
        BlueskyRepository(settings.bluesky_handle, settings.bluesky_app_password),
    ]

    collector_service = CollectorService(
        repositories, seen_post_repository, raw_archive_repository, alert_notifier
    )
    analyzer_service = AnalyzerService(settings.gemini_api_key, settings.gemini_model, alert_notifier)
    review_service = ReviewService(settings.gemini_api_key, settings.gemini_model, alert_notifier)
    keyword_analysis_service = KeywordAnalysisService(
        settings.gemini_api_key, settings.gemini_model, alert_notifier
    )
    notify_service = NotifyService()

    controller = DailyController(
        collector_service=collector_service,
        analyzer_service=analyzer_service,
        review_service=review_service,
        keyword_analysis_service=keyword_analysis_service,
        notify_service=notify_service,
        discord_notifier=discord_notifier,
        alert_notifier=alert_notifier,
        seen_post_repository=seen_post_repository,
        idea_archive_repository=idea_archive_repository,
        review_archive_repository=review_archive_repository,
        keyword_score_repository=keyword_score_repository,
        discord_webhook_url=settings.discord_webhook_url,
        discord_review_webhook_url=settings.discord_review_webhook_url,
        discord_keyword_webhook_url=settings.discord_keyword_webhook_url,
    )
    controller.run()


if __name__ == "__main__":
    main()
