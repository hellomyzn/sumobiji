import logging
from datetime import date, timedelta

from config.keywords import BLUESKY_KEYWORDS, HACKERNEWS_KEYWORDS
from notifier.discord_notifier import DiscordNotifier
from repository.github_issue_repository import GithubIssueRepository
from repository.keyword_score_repository import KeywordScoreRepository
from service.keyword_tuning_service import KeywordTuningService
from service.notify_service import NotifyService

logger = logging.getLogger(__name__)

ISSUE_LABEL = "keyword-tuning"
LOOKBACK_DAYS = 7


class KeywordTuningController:
    def __init__(
        self,
        keyword_score_repository: KeywordScoreRepository,
        keyword_tuning_service: KeywordTuningService,
        github_issue_repository: GithubIssueRepository,
        notify_service: NotifyService,
        discord_notifier: DiscordNotifier,
        discord_keyword_webhook_url: str,
    ) -> None:
        self._keyword_score_repository = keyword_score_repository
        self._keyword_tuning_service = keyword_tuning_service
        self._github_issue_repository = github_issue_repository
        self._notify_service = notify_service
        self._discord_notifier = discord_notifier
        self._discord_keyword_webhook_url = discord_keyword_webhook_url

    def run(self) -> None:
        cumulative = self._keyword_score_repository.load_cumulative()
        if not cumulative:
            logger.info("No keyword score data found. Skipping weekly tuning.")
            return

        current_keywords = HACKERNEWS_KEYWORDS + BLUESKY_KEYWORDS
        result = self._keyword_tuning_service.propose(cumulative, current_keywords)

        end_date = date.today()
        start_date = end_date - timedelta(days=LOOKBACK_DAYS)

        issue_url: str | None = None
        if result.action_required:
            title = self._keyword_tuning_service.build_issue_title(start_date, end_date)
            body = self._keyword_tuning_service.build_issue_body(result, start_date, end_date)
            issue_url = self._github_issue_repository.create_issue(title, body, [ISSUE_LABEL])

        message = self._notify_service.build_keyword_tuning_message(
            result, start_date, end_date, issue_url
        )
        self._discord_notifier.send_all(self._discord_keyword_webhook_url, message)
