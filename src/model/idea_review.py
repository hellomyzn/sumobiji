from dataclasses import dataclass


@dataclass
class ReviewScores:
    trend_fit: int
    feasibility: int
    demand_evidence: int
    differentiation: int

    @property
    def total(self) -> int:
        return self.trend_fit + self.feasibility + self.demand_evidence + self.differentiation


@dataclass
class IdeaReview:
    idea: str
    pain_point: list[str]
    validation_step: list[str]
    source_urls: list[str]
    scores: ReviewScores
    verdict: str
    reasoning: str
    reviewed_by: str = "gemini"
