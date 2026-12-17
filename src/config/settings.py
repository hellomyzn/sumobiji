import os
from dataclasses import dataclass


@dataclass
class Settings:
    discord_webhook_url: str
    discord_review_webhook_url: str
    discord_keyword_webhook_url: str
    gemini_api_key: str
    gemini_model: str
    bluesky_handle: str
    bluesky_app_password: str
    footprints_dir: str

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            discord_webhook_url=os.environ["DISCORD_WEBHOOK_URL"],
            discord_review_webhook_url=os.environ["DISCORD_REVIEW_WEBHOOK_URL"],
            discord_keyword_webhook_url=os.environ["DISCORD_KEYWORD_WEBHOOK_URL"],
            gemini_api_key=os.environ["GEMINI_API_KEY"],
            gemini_model=os.environ.get("GEMINI_MODEL") or "gemini-flash-latest",
            bluesky_handle=os.environ["BLUESKY_HANDLE"],
            bluesky_app_password=os.environ["BLUESKY_APP_PASSWORD"],
            footprints_dir=os.environ["FOOTPRINTS_DIR"],
        )
