import asyncio

import pytest

from app.models import SourceBook
from app.services.scrapers.base import BaseMetadataScraper


class ParallelScraper(BaseMetadataScraper):
    def __init__(self) -> None:
        self.started = asyncio.Event()
        self.stopped = asyncio.Event()

    async def search(self, query: str, author: str | None = None) -> list[SourceBook]:
        async def primary() -> list[SourceBook]:
            await self.started.wait()
            if query == "wait":
                await asyncio.Event().wait()
            return [SourceBook(source="test", title=query, detail_url="")]

        async def fallback() -> list[SourceBook]:
            self.started.set()
            try:
                await asyncio.Event().wait()
                return []
            finally:
                self.stopped.set()

        return await self._prefer_primary_results(primary=primary, fallback=fallback)


def test_cancelling_search_stops_parallel_fallback() -> None:
    async def run() -> None:
        scraper = ParallelScraper()
        task = asyncio.create_task(scraper.search("wait"))
        await asyncio.wait_for(scraper.started.wait(), timeout=1)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert scraper.stopped.is_set()

    asyncio.run(run())


def test_primary_result_stops_unused_fallback() -> None:
    async def run() -> None:
        scraper = ParallelScraper()
        result = await asyncio.wait_for(scraper.search("1984"), timeout=1)
        assert result[0].title == "1984"
        assert scraper.stopped.is_set()

    asyncio.run(run())
