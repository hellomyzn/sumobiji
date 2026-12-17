from dataclasses import dataclass


@dataclass
class KeywordStat:
    keyword: str
    hit_count: int
    noise_rate: float
    idea_link_score: float
