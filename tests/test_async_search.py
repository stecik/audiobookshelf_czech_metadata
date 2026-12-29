import asyncio
import threading

from app.models import SourceBook
from app.services.normalizers.audiobookshelf import AudiobookshelfNormalizer
from app.services.provider import MetadataProviderService
from app.services.scrapers.audiolibrix import AudiolibrixScraper
from app.services.scrapers.base import BaseMetadataScraper


def test_html_search_and_detail_parsing_run_off_the_event_loop() -> None:
    class Client:
        async def get_text(self, *args, **kwargs) -> str:
            assert threading.get_ident() == loop_thread
            return "<html></html>"

    class Scraper(AudiolibrixScraper):
        def parse_search_results(self, html: str) -> list[SourceBook]:
            assert threading.get_ident() != loop_thread
            return [SourceBook(source=self.source_name, title="1984", detail_url="/1984")]

        def parse_detail_page(self, html: str, *, partial=None) -> SourceBook:
            assert threading.get_ident() != loop_thread
            return partial.model_copy(update={"detail_loaded": True})

    async def run() -> None:
        scraper = Scraper(http_client=Client())  # type: ignore[arg-type]
        (book,) = await scraper.search("1984")
        assert (await scraper.enrich(book)).detail_loaded

    loop_thread = threading.get_ident()
    asyncio.run(run())


def test_loaded_duplicate_supplies_metadata_without_another_request() -> None:
    class Scraper(BaseMetadataScraper):
        source_name = "test"

        async def search(self, query: str, author: str | None = None) -> list[SourceBook]:
            card = SourceBook(source=self.source_name, source_id="1", title=query, detail_url="/1")
            return [card, card.model_copy(update={"description": "Complete", "detail_loaded": True})]

        async def enrich(self, item: SourceBook) -> SourceBook:
            raise AssertionError("detail is already available")

    service = MetadataProviderService(
        scrapers=[Scraper()], normalizer=AudiobookshelfNormalizer(), detail_enrichment_limit=1
    )
    result = asyncio.run(service.search(query="1984"))
    assert [match.description for match in result.matches] == ["Complete"]


def test_concurrent_sources_and_details_keep_position_limit_and_unique_ids() -> None:
    async def run() -> None:
        searches = set()
        details = []
        searched = asyncio.Event()
        enriched = asyncio.Event()

        class Scraper(BaseMetadataScraper):
            def __init__(self, source: str) -> None:
                self.source_name = source

            async def search(self, query: str, author: str | None = None) -> list[SourceBook]:
                searches.add(self.source_name)
                if len(searches) == 2:
                    searched.set()
                await searched.wait()
                book = SourceBook(source=self.source_name, source_id="1", title=query, detail_url="/1")
                if self.source_name == "a":
                    return [book, book]
                return [book, book.model_copy(update={"source_id": "2"}), book]

            async def enrich(self, item: SourceBook) -> SourceBook:
                details.append((item.source, item.source_id))
                if len(set(details)) == 2:
                    enriched.set()
                await enriched.wait()
                return item.model_copy(update={"description": item.source, "detail_loaded": True})

        service = MetadataProviderService(
            scrapers=[Scraper("a"), Scraper("b")],
            normalizer=AudiobookshelfNormalizer(),
            detail_enrichment_limit=3,
        )
        response = await asyncio.wait_for(service.search(query="1984"), timeout=2)
        assert sorted(details) == [("a", "1"), ("b", "1")]
        assert [match.description for match in response.matches] == ["a", "b", None]

    asyncio.run(run())
