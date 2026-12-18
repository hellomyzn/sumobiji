import logging

import requests

logger = logging.getLogger(__name__)

GITHUB_API_BASE = "https://api.github.com"


class GithubIssueRepository:
    def __init__(self, token: str, repository: str) -> None:
        self._token = token
        self._repository = repository

    def create_issue(self, title: str, body: str, labels: list[str]) -> str | None:
        url = f"{GITHUB_API_BASE}/repos/{self._repository}/issues"
        headers = {
            "Authorization": f"Bearer {self._token}",
            "Accept": "application/vnd.github+json",
        }
        payload = {"title": title, "body": body, "labels": labels}

        try:
            response = requests.post(url, json=payload, headers=headers, timeout=10)
            response.raise_for_status()
        except requests.RequestException:
            logger.exception("Failed to create GitHub issue")
            return None

        return response.json().get("html_url")
