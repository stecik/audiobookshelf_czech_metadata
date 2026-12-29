from __future__ import annotations

import asyncio
from pathlib import Path

from app.services.normalizers.audiobookshelf import AudiobookshelfNormalizer
from app.services.provider import MetadataProviderService
from app.services.scrapers.kanopa import KanopaScraper


FIXTURES_DIR = Path(__file__).parent / "fixtures"
SEARCH_HTML = (FIXTURES_DIR / "kanopa_search_hypoteza_zla.html").read_text(encoding="utf-8")
DETAIL_HTML = (FIXTURES_DIR / "kanopa_detail_hypoteza_zla.html").read_text(encoding="utf-8")
DETAIL_URL = "https://kanopa.cz/titul/hypoteza-zla/"


class DummyHttpClient:
    async def get_text(self, *args, **kwargs) -> str:
        raise AssertionError("Network access is not expected in parser tests")


def build_scraper() -> KanopaScraper:
    return KanopaScraper(http_client=DummyHttpClient())  # type: ignore[arg-type]


def test_parse_search_results_fixture_extracts_matches() -> None:
    books = build_scraper().parse_search_results(SEARCH_HTML)
    assert len(books) == 1
    book = books[0]
    assert book.source_id == "hypoteza-zla"
    assert book.title == "Hypotéza zla"
    assert book.detail_url == DETAIL_URL
    assert book.authors == ["Donato Carrisi"]
    assert book.narrators == ["Jan Šťastný"]
    assert book.cover_url == (
        "https://d2goxadx7lcxc.cloudfront.net/wp-content/uploads/2026/07/"
        "HypotezaZla_2000x2000_nahledovka-300x300.webp"
    )
    assert not book.detail_loaded


def test_search_skips_empty_invalid_and_duplicate_cards() -> None:
    scraper = build_scraper()
    assert scraper.parse_search_results('<div class="kanopa-search-results__empty"></div>') == []
    invalid = "".join(
        SEARCH_HTML.replace(DETAIL_URL, href)
        for href in ("", "https://example.org/titul/book/", "/autor/osoba/", "/titul/../")
    )
    unrelated = SEARCH_HTML.replace("kanopa-search-results__item", "other").replace(
        DETAIL_URL, "/titul/other/"
    )
    duplicate = SEARCH_HTML.replace(DETAIL_URL, "/titul/hypoteza-zla/")
    books = scraper.parse_search_results(invalid + unrelated + SEARCH_HTML + duplicate)
    assert [book.detail_url for book in books] == [DETAIL_URL]


def test_parse_detail_page_fixture_extracts_enriched_metadata() -> None:
    enriched = build_scraper().parse_detail_page(DETAIL_HTML)
    assert enriched.title == "Hypotéza zla"
    assert enriched.authors == ["Donato Carrisi"]
    assert enriched.narrators == ["Jan Šťastný"]
    assert enriched.publishers == ["KANOPA"]
    assert enriched.duration_minutes == 849
    assert enriched.genres == ["Detektivky", "Thrillery"]
    assert enriched.tags == ["Detektivka", "Mysteriózní"]
    assert enriched.series_name == "Mila Vasquez"
    assert enriched.series_sequence == "2"
    assert enriched.published_year is None
    assert enriched.description is not None
    assert enriched.description.startswith("Hypotéza zla je napínavým pokračováním")
    assert enriched.cover_url == (
        "https://kanopa.cz/wp-content/uploads/2026/07/HypotezaZla_2000x2000_nahledovka.webp"
    )
    assert enriched.detail_loaded


def test_bad_cover_does_not_discard_the_book_or_valid_thumbnail() -> None:
    scraper = build_scraper()
    malformed = SEARCH_HTML.replace("https://d2goxadx7lcxc.cloudfront.net", "https://[")
    book = scraper.parse_search_results(malformed)[0]
    assert book.cover_url is None
    broken_link = DETAIL_HTML.replace('href="https://kanopa.cz/wp-content/', 'href="https://[/')
    enriched = scraper.parse_detail_page(broken_link, partial=book)
    assert enriched.cover_url and enriched.cover_url.endswith("-1024x1024.webp")


def test_incomplete_detail_preserves_search_metadata() -> None:
    scraper = build_scraper()
    partial = scraper.parse_search_results(SEARCH_HTML)[0]
    enriched = scraper.parse_detail_page("<html></html>", partial=partial)
    assert enriched == partial.model_copy(update={"detail_loaded": True})


def test_provider_uses_one_title_search_and_one_detail_with_author() -> None:
    calls = []

    class RecordingHttpClient:
        async def get_text(self, url: str, *, params=None) -> str:
            calls.append((url, params))
            if url == "https://kanopa.cz/" and params == {"s": "Hypotéza zla"}:
                return SEARCH_HTML + SEARCH_HTML
            if url == DETAIL_URL and params is None:
                return DETAIL_HTML
            raise AssertionError(f"Unexpected request: {url} {params}")

    service = MetadataProviderService(
        scrapers=[KanopaScraper(http_client=RecordingHttpClient())],  # type: ignore[arg-type]
        normalizer=AudiobookshelfNormalizer(),
    )
    result = asyncio.run(service.search(query=" Hypotéza  zla ", author="Donato Carrisi"))

    assert calls == [("https://kanopa.cz/", {"s": "Hypotéza zla"}), (DETAIL_URL, None)]
    assert len(result.matches) == 1
    match = result.matches[0]
    assert match.title == "Hypotéza zla"
    assert match.author == "Donato Carrisi"
    assert match.narrator == "Jan Šťastný"
    assert match.duration == 849
    assert match.series and match.series[0].sequence == "2"
    assert match.matchConfidence == 1.0
