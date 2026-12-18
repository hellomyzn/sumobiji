import logging

from config.settings import KeywordTuningSettings
from controller.keyword_tuning_controller import KeywordTuningController
from notifier.discord_notifier import DiscordNotifier
from repository.github_issue_repository import GithubIssueRepository
from repository.keyword_score_repository import KeywordScoreRepository
from service.keyword_tuning_service import KeywordTuningService
from service.notify_service import NotifyService

logging.basicConfig(level=logging.INFO)


def main() -> None:
    settings = KeywordTuningSettings.from_env()

    keyword_score_repository = KeywordScoreRepository(settings.footprints_dir)
    keyword_tuning_service = KeywordTuningService(settings.gemini_api_key, settings.gemini_model)
    github_issue_repository = GithubIssueRepository(settings.github_token, settings.github_repository)
    notify_service = NotifyService()
    discord_notifier = DiscordNotifier()

    controller = KeywordTuningController(
        keyword_score_repository=keyword_score_repository,
        keyword_tuning_service=keyword_tuning_service,
        github_issue_repository=github_issue_repository,
        notify_service=notify_service,
        discord_notifier=discord_notifier,
        discord_keyword_webhook_url=settings.discord_keyword_webhook_url,
    )
    controller.run()


if __name__ == "__main__":
    main()
