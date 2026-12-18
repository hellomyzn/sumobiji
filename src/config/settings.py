import os
from dataclasses import dataclass
from zoneinfo import ZoneInfo

JST = ZoneInfo("Asia/Tokyo")


@dataclass
class Settings:
    discord_webhook_url: str
    discord_review_webhook_url: str
    discord_keyword_webhook_url: str
    discord_alert_webhook_url: str
    gemini_api_key: str
    gemini_model: str
    bluesky_handle: str
    bluesky_app_password: str
    footprints_dir: str
    github_server_url: str
    github_repository: str
    github_run_id: str

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            discord_webhook_url=os.environ["DISCORD_WEBHOOK_URL"],
            discord_review_webhook_url=os.environ["DISCORD_REVIEW_WEBHOOK_URL"],
            discord_keyword_webhook_url=os.environ["DISCORD_KEYWORD_WEBHOOK_URL"],
            discord_alert_webhook_url=os.environ["DISCORD_ALERT_WEBHOOK_URL"],
            gemini_api_key=os.environ["GEMINI_API_KEY"],
            gemini_model=os.environ.get("GEMINI_MODEL") or "gemini-flash-latest",
            bluesky_handle=os.environ["BLUESKY_HANDLE"],
            bluesky_app_password=os.environ["BLUESKY_APP_PASSWORD"],
            footprints_dir=os.environ["FOOTPRINTS_DIR"],
            github_server_url=os.environ.get("GITHUB_SERVER_URL", ""),
            github_repository=os.environ.get("GITHUB_REPOSITORY", ""),
            github_run_id=os.environ.get("GITHUB_RUN_ID", ""),
        )


@dataclass
class KeywordTuningSettings:
    discord_keyword_webhook_url: str
    discord_alert_webhook_url: str
    gemini_api_key: str
    gemini_model: str
    footprints_dir: str
    github_token: str
    github_repository: str
    github_server_url: str
    github_run_id: str

    @classmethod
    def from_env(cls) -> "KeywordTuningSettings":
        return cls(
            discord_keyword_webhook_url=os.environ["DISCORD_KEYWORD_WEBHOOK_URL"],
            discord_alert_webhook_url=os.environ["DISCORD_ALERT_WEBHOOK_URL"],
            gemini_api_key=os.environ["GEMINI_API_KEY"],
            gemini_model=os.environ.get("GEMINI_MODEL") or "gemini-flash-latest",
            footprints_dir=os.environ["FOOTPRINTS_DIR"],
            github_token=os.environ["GITHUB_TOKEN"],
            github_repository=os.environ["GITHUB_REPOSITORY"],
            github_server_url=os.environ.get("GITHUB_SERVER_URL", ""),
            github_run_id=os.environ.get("GITHUB_RUN_ID", ""),
        )
