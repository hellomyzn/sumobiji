from dataclasses import dataclass


@dataclass
class BusinessIdea:
    pain_point: list[str]
    idea: str
    validation_step: list[str]
    source_urls: list[str]
