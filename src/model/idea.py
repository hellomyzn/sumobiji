from dataclasses import dataclass


@dataclass
class BusinessIdea:
    pain_point: str
    idea: str
    validation_step: str
    source_urls: list[str]
