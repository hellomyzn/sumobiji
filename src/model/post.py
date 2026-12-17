from dataclasses import dataclass, field


@dataclass
class CollectedPost:
    id: str
    source: str
    text: str
    url: str
    created_at: str
    raw: dict = field(default_factory=dict)
    matched_keywords: list[str] = field(default_factory=list)
