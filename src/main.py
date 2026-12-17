import logging

from config.settings import Settings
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

    repositories: list[SourceRepository] = [
        HackernewsRepository(),
        BlueskyRepository(settings.bluesky_handle, settings.bluesky_app_password),
    ]

    collector_service = CollectorService(repositories, seen_post_repository, raw_archive_repository)
    analyzer_service = AnalyzerService(settings.gemini_api_key, settings.gemini_model)
    review_service = ReviewService(settings.gemini_api_key, settings.gemini_model)
    keyword_analysis_service = KeywordAnalysisService(settings.gemini_api_key, settings.gemini_model)
    notify_service = NotifyService()
    discord_notifier = DiscordNotifier()

    controller = DailyController(
        collector_service=collector_service,
        analyzer_service=analyzer_service,
        review_service=review_service,
        keyword_analysis_service=keyword_analysis_service,
        notify_service=notify_service,
        discord_notifier=discord_notifier,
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
