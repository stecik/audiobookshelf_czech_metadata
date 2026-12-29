from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable

from app.models import SourceBook


class BaseMetadataScraper(ABC):
    source_name: str

    @abstractmethod
    async def search(self, query: str, author: str | None = None) -> list[SourceBook]:
        raise NotImplementedError

    async def enrich(self, item: SourceBook) -> SourceBook:
        return item

    async def _prefer_primary_results(
        self,
        *,
        primary: Callable[[], Awaitable[list[SourceBook]]],
        fallback: Callable[[], Awaitable[list[SourceBook]]] | None = None,
    ) -> list[SourceBook]:
        primary_task = asyncio.create_task(primary())
        if fallback is None:
            return await primary_task

        fallback_task = asyncio.create_task(fallback())
        try:
            primary_results = await primary_task
            return primary_results or await fallback_task
        finally:
            # A timeout cancels the caller even while the primary is still pending.
            # Also retrieve any error from a fallback that finished first.
            fallback_task.cancel()
            await asyncio.gather(fallback_task, return_exceptions=True)
