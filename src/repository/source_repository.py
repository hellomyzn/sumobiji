from typing import Protocol

from model.post import CollectedPost


class SourceRepository(Protocol):
    def fetch(self) -> list[CollectedPost]: ...
