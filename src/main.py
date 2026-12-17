import logging

from config.settings import Settings
from controller.daily_controller import DailyController
from notifier.discord_notifier import DiscordNotifier
from repository.bluesky_repository import BlueskyRepository
from repository.hackernews_repository import HackernewsRepository
from repository.idea_archive_repository import IdeaArchiveRepository
from repository.raw_archive_repository import RawArchiveRepository
from repository.seen_post_repository import SeenPostRepository
from repository.source_repository import SourceRepository
from service.analyzer_service import AnalyzerService
from service.collector_service import CollectorService
from service.notify_service import NotifyService

logging.basicConfig(level=logging.INFO)


def main() -> None:
    settings = Settings.from_env()

    seen_post_repository = SeenPostRepository(settings.footprints_dir)
    raw_archive_repository = RawArchiveRepository(settings.footprints_dir)
    idea_archive_repository = IdeaArchiveRepository(settings.footprints_dir)

    repositories: list[SourceRepository] = [
        HackernewsRepository(),
        BlueskyRepository(settings.bluesky_handle, settings.bluesky_app_password),
    ]

    collector_service = CollectorService(repositories, seen_post_repository, raw_archive_repository)
    analyzer_service = AnalyzerService(settings.gemini_api_key, settings.gemini_model)
    notify_service = NotifyService()
    discord_notifier = DiscordNotifier()

    controller = DailyController(
        collector_service=collector_service,
        analyzer_service=analyzer_service,
        notify_service=notify_service,
        discord_notifier=discord_notifier,
        seen_post_repository=seen_post_repository,
        idea_archive_repository=idea_archive_repository,
        discord_webhook_url=settings.discord_webhook_url,
    )
    controller.run()


if __name__ == "__main__":
    main()
