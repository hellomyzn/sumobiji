import logging
import time
from typing import Protocol

import requests

logger = logging.getLogger(__name__)


class DiscordSender(Protocol):
    def send(self, webhook_url: str, payload: dict) -> None: ...


class DiscordNotifier:
    def send(self, webhook_url: str, payload: dict) -> None:
        try:
            response = requests.post(webhook_url, json=payload, timeout=10)
            response.raise_for_status()
        except requests.RequestException:
            logger.exception("Discord notification failed")

    def send_all(self, webhook_url: str, payloads: list[dict], delay_seconds: float = 1.0) -> None:
        for index, payload in enumerate(payloads):
            self.send(webhook_url, payload)
            if index < len(payloads) - 1:
                time.sleep(delay_seconds)
