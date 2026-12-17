import logging
from collections import Counter
from datetime import date

from notifier.discord_notifier import DiscordNotifier
from repository.idea_archive_repository import IdeaArchiveRepository
from repository.seen_post_repository import SeenPostRepository
from service.analyzer_service import AnalyzerService
from service.collector_service import CollectorService
from service.notify_service import NotifyService

logger = logging.getLogger(__name__)


class DailyController:
    def __init__(
        self,
        collector_service: CollectorService,
        analyzer_service: AnalyzerService,
        notify_service: NotifyService,
        discord_notifier: DiscordNotifier,
        seen_post_repository: SeenPostRepository,
        idea_archive_repository: IdeaArchiveRepository,
        discord_webhook_url: str,
    ) -> None:
        self._collector_service = collector_service
        self._analyzer_service = analyzer_service
        self._notify_service = notify_service
        self._discord_notifier = discord_notifier
        self._seen_post_repository = seen_post_repository
        self._idea_archive_repository = idea_archive_repository
        self._discord_webhook_url = discord_webhook_url

    def run(self) -> None:
        posts = self._collector_service.collect_new_posts()
        if not posts:
            logger.info("No new posts found. Skipping.")
            return

        ideas = self._analyzer_service.analyze(posts)
        if not ideas:
            logger.info("No ideas generated. Skipping notification.")
            return

        today = date.today()
        self._idea_archive_repository.save(ideas, today)

        source_counts = Counter(post.source for post in posts)
        messages = self._notify_service.build_discord_messages(ideas, today, dict(source_counts))
        self._discord_notifier.send_all(self._discord_webhook_url, messages)

        today_str = today.isoformat()
        for post in posts:
            self._seen_post_repository.mark_seen(post.source, post.id, today_str)
        for source in source_counts:
            self._seen_post_repository.prune_old(source)
