import logging
from collections import Counter
from datetime import date

from model.idea import BusinessIdea
from model.idea_review import IdeaReview
from model.post import CollectedPost
from notifier.discord_notifier import DiscordNotifier
from repository.idea_archive_repository import IdeaArchiveRepository
from repository.keyword_score_repository import KeywordScoreRepository
from repository.review_archive_repository import ReviewArchiveRepository
from repository.seen_post_repository import SeenPostRepository
from service.analyzer_service import AnalyzerService
from service.collector_service import CollectorService
from service.keyword_analysis_service import KeywordAnalysisService
from service.notify_service import NotifyService
from service.review_service import ReviewService

logger = logging.getLogger(__name__)


class DailyController:
    def __init__(
        self,
        collector_service: CollectorService,
        analyzer_service: AnalyzerService,
        review_service: ReviewService,
        keyword_analysis_service: KeywordAnalysisService,
        notify_service: NotifyService,
        discord_notifier: DiscordNotifier,
        seen_post_repository: SeenPostRepository,
        idea_archive_repository: IdeaArchiveRepository,
        review_archive_repository: ReviewArchiveRepository,
        keyword_score_repository: KeywordScoreRepository,
        discord_webhook_url: str,
        discord_review_webhook_url: str,
        discord_keyword_webhook_url: str,
    ) -> None:
        self._collector_service = collector_service
        self._analyzer_service = analyzer_service
        self._review_service = review_service
        self._keyword_analysis_service = keyword_analysis_service
        self._notify_service = notify_service
        self._discord_notifier = discord_notifier
        self._seen_post_repository = seen_post_repository
        self._idea_archive_repository = idea_archive_repository
        self._review_archive_repository = review_archive_repository
        self._keyword_score_repository = keyword_score_repository
        self._discord_webhook_url = discord_webhook_url
        self._discord_review_webhook_url = discord_review_webhook_url
        self._discord_keyword_webhook_url = discord_keyword_webhook_url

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

        reviews = self._review_ideas(ideas, posts, today)
        self._analyze_keywords(posts, reviews, today)

        today_str = today.isoformat()
        for post in posts:
            self._seen_post_repository.mark_seen(post.source, post.id, today_str)
        for source in source_counts:
            self._seen_post_repository.prune_old(source)

    def _review_ideas(
        self, ideas: list[BusinessIdea], posts: list[CollectedPost], today: date
    ) -> list[IdeaReview]:
        if self._review_archive_repository.exists(today):
            logger.info("Ideas already reviewed today. Skipping review step.")
            return []

        reviews = self._review_service.review(ideas, posts)
        if not reviews:
            logger.info("No reviews generated. Skipping review notification.")
            return []

        self._review_archive_repository.save(reviews, today)
        review_messages = self._notify_service.build_review_messages(reviews, today)
        self._discord_notifier.send_all(self._discord_review_webhook_url, review_messages)
        return reviews

    def _analyze_keywords(
        self, posts: list[CollectedPost], reviews: list[IdeaReview], today: date
    ) -> None:
        stats = self._keyword_analysis_service.analyze(posts, reviews)
        if not stats:
            logger.info("No keyword stats generated. Skipping keyword notification.")
            return

        self._keyword_score_repository.append_daily_result(today, stats)
        keyword_messages = self._notify_service.build_keyword_messages(stats, today)
        self._discord_notifier.send_all(self._discord_keyword_webhook_url, keyword_messages)
