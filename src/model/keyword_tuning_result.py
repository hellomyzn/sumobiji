from dataclasses import dataclass


@dataclass
class RemoveCandidate:
    keyword: str
    hit_count: int
    noise_rate: float
    idea_link_score: float
    suggestion: str
    reason: str


@dataclass
class WatchKeyword:
    keyword: str
    reason: str


@dataclass
class KeepKeyword:
    keyword: str
    noise_rate: float


@dataclass
class KeywordTuningResult:
    action_required: bool
    summary: str
    remove_candidates: list[RemoveCandidate]
    watch: list[WatchKeyword]
    keep: list[KeepKeyword]
