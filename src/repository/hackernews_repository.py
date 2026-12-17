import logging

import requests

from config.keywords import HACKERNEWS_KEYWORDS
from model.post import CollectedPost

logger = logging.getLogger(__name__)

SEARCH_URL = "https://hn.algolia.com/api/v1/search_by_date"


class HackernewsRepository:
    def fetch(self) -> list[CollectedPost]:
        posts: list[CollectedPost] = []
        for keyword in HACKERNEWS_KEYWORDS:
            posts.extend(self._search(keyword))
        return posts

    def _search(self, keyword: str) -> list[CollectedPost]:
        try:
            response = requests.get(
                SEARCH_URL,
                params={"query": keyword, "tags": "(story,comment)"},
                timeout=10,
            )
            response.raise_for_status()
        except requests.RequestException:
            logger.exception("Hacker News search failed for keyword=%s", keyword)
            return []

        hits = response.json().get("hits", [])
        posts: list[CollectedPost] = []
        for hit in hits:
            object_id = hit.get("objectID")
            text = hit.get("story_title") or hit.get("title") or hit.get("comment_text") or ""
            if not object_id or not text:
                continue
            posts.append(
                CollectedPost(
                    id=object_id,
                    source="hackernews",
                    text=text,
                    url=hit.get("story_url") or f"https://news.ycombinator.com/item?id={object_id}",
                    created_at=hit.get("created_at", ""),
                    raw=hit,
                    matched_keywords=[keyword],
                )
            )
        return posts
