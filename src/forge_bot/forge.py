"""What a forge can do, and the in-memory forge used by tests and dry runs."""

from typing import Protocol


class Forge(Protocol):
    async def comment(self, path: str, line: int, body: str) -> None: ...


class MemoryForge:
    """Keeps comments in a list and posts nothing. It does not deduplicate: that is the journal's job."""

    def __init__(self, token: str | None = None) -> None:
        self._token = token
        self.comments: list[dict[str, object]] = []

    async def comment(self, path: str, line: int, body: str) -> None:
        self.comments.append({'path': path, 'line': line, 'body': body})
