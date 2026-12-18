import logging
from collections import Counter
from datetime import date, datetime

from config.settings import JST
from model.idea import BusinessIdea
from model.idea_review import IdeaReview
from model.keyword_stat import KeywordStat
from model.post import CollectedPost
from notifier.discord_notifier import DiscordNotifier
from repository.idea_archive_repository import IdeaArchiveRepository
from repository.keyword_score_repository import KeywordScoreRepository
from repository.review_archive_repository import ReviewArchiveRepository
from repository.seen_post_repository import SeenPostRepository
from service.alert_notifier import AlertNotifier
from service.analyzer_service import AnalyzerService
from service.collector_service import CollectorService
from service.keyword_analysis_service import KeywordAnalysisService
from service.notify_service import NOISE_RATE_WARNING_THRESHOLD, NotifyService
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
        alert_notifier: AlertNotifier,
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
        self._alert_notifier = alert_notifier
        self._seen_post_repository = seen_post_repository
        self._idea_archive_repository = idea_archive_repository
        self._review_archive_repository = review_archive_repository
        self._keyword_score_repository = keyword_score_repository
        self._discord_webhook_url = discord_webhook_url
        self._discord_review_webhook_url = discord_review_webhook_url
        self._discord_keyword_webhook_url = discord_keyword_webhook_url

    def run(self) -> None:
        self._alert_notifier.notify_run_started()
        try:
            self._run()
        except Exception as error:
            logger.exception("Daily run crashed")
            self._alert_notifier.notify_run_crashed(error=str(error))
            raise

    def _run(self) -> None:
        posts = self._collector_service.collect_new_posts()
        if not posts:
            logger.info("No new posts found. Skipping.")
            self._notify_summary(post_count=0, idea_count=0, reviews=[], stats=[])
            return

        ideas = self._analyzer_service.analyze(posts)
        if not ideas:
            logger.info("No ideas generated. Skipping notification.")
            self._notify_summary(post_count=len(posts), idea_count=0, reviews=[], stats=[])
            return

        run_at = datetime.now(JST)
        today = run_at.date()
        self._idea_archive_repository.save(ideas, run_at)

        source_counts = Counter(post.source for post in posts)
        messages = self._notify_service.build_discord_messages(ideas, run_at, dict(source_counts))
        self._discord_notifier.send_all(self._discord_webhook_url, messages)

        reviews = self._review_ideas(ideas, posts, run_at)
        stats = self._analyze_keywords(posts, reviews, today)

        today_str = today.isoformat()
        for post in posts:
            self._seen_post_repository.mark_seen(post.source, post.id, today_str)
        for source in source_counts:
            self._seen_post_repository.prune_old(source)

        self._notify_summary(post_count=len(posts), idea_count=len(ideas), reviews=reviews, stats=stats)

    def _notify_summary(
        self,
        *,
        post_count: int,
        idea_count: int,
        reviews: list[IdeaReview],
        stats: list[KeywordStat],
    ) -> None:
        pursue_count = sum(1 for review in reviews if review.verdict == "pursue")
        warning_keyword_count = sum(
            1
            for stat in stats
            if stat.noise_rate >= NOISE_RATE_WARNING_THRESHOLD or stat.idea_link_score == 0
        )
        self._alert_notifier.notify_daily_summary(
            post_count=post_count,
            idea_count=idea_count,
            pursue_count=pursue_count,
            warning_keyword_count=warning_keyword_count,
        )

    def _review_ideas(
        self, ideas: list[BusinessIdea], posts: list[CollectedPost], run_at: datetime
    ) -> list[IdeaReview]:
        reviews = self._review_service.review(ideas, posts)
        if not reviews:
            logger.info("No reviews generated. Skipping review notification.")
            return []

        self._review_archive_repository.save(reviews, run_at)
        review_messages = self._notify_service.build_review_messages(reviews, run_at)
        self._discord_notifier.send_all(self._discord_review_webhook_url, review_messages)
        return reviews

    def _analyze_keywords(
        self, posts: list[CollectedPost], reviews: list[IdeaReview], today: date
    ) -> list[KeywordStat]:
        stats = self._keyword_analysis_service.analyze(posts, reviews)
        if not stats:
            logger.info("No keyword stats generated. Skipping keyword notification.")
            return []

        self._keyword_score_repository.append_daily_result(today, stats)
        keyword_messages = self._notify_service.build_keyword_messages(stats, today)
        self._discord_notifier.send_all(self._discord_keyword_webhook_url, keyword_messages)
        return stats
