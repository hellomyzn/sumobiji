import logging

import requests

logger = logging.getLogger(__name__)


class DiscordNotifier:
    def send(self, webhook_url: str, payload: dict) -> None:
        try:
            response = requests.post(webhook_url, json=payload, timeout=10)
            response.raise_for_status()
        except requests.RequestException:
            logger.exception("Discord notification failed")
