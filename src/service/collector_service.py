import logging
from datetime import date

from model.post import CollectedPost
from repository.raw_archive_repository import RawArchiveRepository
from repository.seen_post_repository import SeenPostRepository
from repository.source_repository import SourceRepository
from service.alert_notifier import AlertNotifier

logger = logging.getLogger(__name__)


class CollectorService:
    def __init__(
        self,
        repositories: list[SourceRepository],
        seen_post_repository: SeenPostRepository,
        raw_archive_repository: RawArchiveRepository,
        alert_notifier: AlertNotifier,
    ) -> None:
        self._repositories = repositories
        self._seen_post_repository = seen_post_repository
        self._raw_archive_repository = raw_archive_repository
        self._alert_notifier = alert_notifier

    def collect_new_posts(self) -> list[CollectedPost]:
        all_posts: list[CollectedPost] = []
        for repository in self._repositories:
            try:
                all_posts.extend(repository.fetch())
            except Exception as error:
                logger.exception("Repository fetch failed: %s", repository)
                self._alert_notifier.notify_step_failed(
                    source=repository.__class__.__name__, error=str(error)
                )

        deduped: dict[str, CollectedPost] = {}
        for post in all_posts:
            existing = deduped.get(post.id)
            if existing is None:
                deduped[post.id] = post
            else:
                existing.matched_keywords = list(
                    dict.fromkeys(existing.matched_keywords + post.matched_keywords)
                )

        new_posts = [
            post
            for post in deduped.values()
            if not self._seen_post_repository.has(post.source, post.id)
        ]

        today = date.today()
        for post in new_posts:
            self._raw_archive_repository.append(post, today)

        return new_posts
