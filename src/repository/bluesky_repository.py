import logging

import requests

from config.keywords import BLUESKY_KEYWORDS
from model.post import CollectedPost

logger = logging.getLogger(__name__)

SESSION_URL = "https://bsky.social/xrpc/com.atproto.server.createSession"
SEARCH_URL = "https://bsky.social/xrpc/app.bsky.feed.searchPosts"


class BlueskyRepository:
    def __init__(self, handle: str, app_password: str) -> None:
        self._handle = handle
        self._app_password = app_password

    def fetch(self) -> list[CollectedPost]:
        token = self._create_session()
        if token is None:
            return []

        posts: list[CollectedPost] = []
        for keyword in BLUESKY_KEYWORDS:
            posts.extend(self._search(keyword, token))
        return posts

    def _create_session(self) -> str | None:
        try:
            response = requests.post(
                SESSION_URL,
                json={"identifier": self._handle, "password": self._app_password},
                timeout=10,
            )
            response.raise_for_status()
        except requests.RequestException:
            logger.exception("Bluesky authentication failed")
            return None
        return response.json().get("accessJwt")

    def _search(self, keyword: str, token: str) -> list[CollectedPost]:
        try:
            response = requests.get(
                SEARCH_URL,
                params={"q": keyword, "lang": "ja"},
                headers={"Authorization": f"Bearer {token}"},
                timeout=10,
            )
            response.raise_for_status()
        except requests.RequestException:
            logger.exception("Bluesky search failed for keyword=%s", keyword)
            return []

        items = response.json().get("posts", [])
        posts: list[CollectedPost] = []
        for item in items:
            uri = item.get("uri")
            record = item.get("record", {})
            text = record.get("text", "")
            if not uri or not text:
                continue
            author_handle = item.get("author", {}).get("handle", "")
            posts.append(
                CollectedPost(
                    id=uri,
                    source="bluesky",
                    text=text,
                    url=f"https://bsky.app/profile/{author_handle}/post/{uri.split('/')[-1]}",
                    created_at=record.get("createdAt", ""),
                    raw=item,
                    matched_keywords=[keyword],
                )
            )
        return posts
