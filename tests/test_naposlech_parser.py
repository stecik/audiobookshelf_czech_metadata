from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest

from app.clients.http import UpstreamFetchError
from app.models import SourceBook
from app.services.scrapers.naposlech import NaposlechScraper


FIXTURES_DIR = Path(__file__).parent / "fixtures"


class DummyHttpClient:
    async def get_json(self, *args, **kwargs) -> object:
        raise AssertionError("Network access is not expected in parser tests")

    async def get_text(self, *args, **kwargs) -> str:
        raise AssertionError("Network access is not expected in parser tests")


class SearchPageClient(DummyHttpClient):
    def __init__(self, html: str) -> None:
        self.html = html
        self.text_url: str | None = None
        self.text_params: dict[str, Any] | None = None

    async def get_text(self, url: str, *args, **kwargs) -> str:
        self.text_url = url
        self.text_params = kwargs.get("params")
        return self.html


def build_scraper() -> NaposlechScraper:
    return NaposlechScraper(http_client=DummyHttpClient())  # type: ignore[arg-type]


def test_parse_search_results_fixture_extracts_api_matches() -> None:
    payload = json.loads((FIXTURES_DIR / "naposlech_search_1984.json").read_text(encoding="utf-8"))

    results = build_scraper().parse_search_results(payload)

    assert len(results) == 3
    assert results[0].source_id == "107223"
    assert results[0].title == "1984"
    assert results[0].detail_url == "https://naposlech.cz/audiokniha/1984-4-2/"
    assert (
        results[0].description
        == "Ve zbídačelém Londýně na území superstátu Oceánie se v dubnu 1984 úředník Ministerstva pravdy Winston Smith přiměje vzepřít."
    )
    assert results[0].detail_loaded is False


def test_parse_search_page_extracts_audiobook_cards_only() -> None:
    html = """
    <div class="uael-post-wrapper">
      <div class="uael-post__thumbnail">
        <a href="https://naposlech.cz/audiokniha/1984-tymp/" title="1984">
          <img src="https://naposlech.cz/wp-content/uploads/2024/09/8681-300x300.jpg" />
        </a>
      </div>
      <div class="uael-post__terms">
        <a>Klasika</a><a>Společenská próza</a>
      </div>
      <h3 class="uael-post__title"><a href="https://naposlech.cz/audiokniha/1984-tymp/">1984</a></h3>
      <div class="uael-post__excerpt">Naděje na změnu se mu naskytne...</div>
      <a class="uael-post__read-more" aria-labelledby="uael-post-107223"></a>
    </div>
    <div class="uael-post-wrapper témata">
      <h3 class="uael-post__title"><a href="https://naposlech.cz/temata/sestkrat-1984-2/">Šestkrát 1984</a></h3>
    </div>
    """

    results = build_scraper().parse_search_page(html)

    assert len(results) == 1
    assert results[0].source_id == "107223"
    assert results[0].title == "1984"
    assert results[0].detail_url == "https://naposlech.cz/audiokniha/1984-tymp/"
    assert results[0].description == "Naděje na změnu se mu naskytne..."
    assert results[0].cover_url == "https://naposlech.cz/wp-content/uploads/2024/09/8681-300x300.jpg"
    assert results[0].genres == ["Klasika", "Společenská próza"]
    assert results[0].detail_loaded is False


def test_search_uses_server_rendered_page_without_probing_rest() -> None:
    html = """
    <div class="uael-post-wrapper">
      <h3 class="uael-post__title"><a href="/audiokniha/1984-tymp/">1984</a></h3>
      <a class="uael-post__read-more" aria-labelledby="uael-post-107223"></a>
    </div>
    """
    http_client = SearchPageClient(html)
    scraper = NaposlechScraper(http_client=http_client)  # type: ignore[arg-type]

    results = asyncio.run(scraper.search(query=" 1984 ", author="George Orwell"))

    assert len(results) == 1
    assert results[0].detail_url == "https://naposlech.cz/audiokniha/1984-tymp/"
    assert http_client.text_url == scraper.SEARCH_PAGE_URL
    assert http_client.text_params == {"s": "1984"}


def test_parse_detail_page_fixture_extracts_enriched_metadata() -> None:
    html = (FIXTURES_DIR / "naposlech_detail_1984.html").read_text(encoding="utf-8")
    partial = SourceBook(
        source="naposlech",
        source_id="107223",
        title="1984",
        detail_url="https://naposlech.cz/audiokniha/1984-4-2/",
        description="Ve zbídačelém Londýně...",
    )

    enriched = build_scraper().parse_detail_page(html, partial=partial)

    assert enriched.title == "1984"
    assert enriched.authors == ["George Orwell"]
    assert enriched.narrators == ["Vasil Fridrich"]
    assert enriched.publishers == ["Tympanum"]
    assert enriched.published_year == "2021"
    assert enriched.cover_url == "https://naposlech.cz/wp-content/uploads/2024/09/8681.jpg"
    assert enriched.genres == ["Klasika", "Novely a povídky", "Společenská próza"]
    assert enriched.duration_minutes == 714
    assert enriched.description is not None
    assert "text: Tympanum" not in enriched.description
    assert enriched.description.startswith("Naděje na změnu se mu naskytne")
    assert enriched.detail_loaded is True


def test_empty_search_does_not_probe_rest() -> None:
    http_client = SearchPageClient("<html></html>")
    scraper = NaposlechScraper(http_client=http_client)  # type: ignore[arg-type]

    results = asyncio.run(scraper.search(query=" 1984 ", author="George Orwell"))

    assert results == []


@pytest.mark.parametrize("status", [429, 503])
def test_search_preserves_page_failure_and_respects_rate_limit(status: int) -> None:
    class FailedClient:
        async def get_text(self, url, **kwargs):
            raise UpstreamFetchError(url=url, reason="unavailable", timeout_seconds=8.0, status_code=status)

        async def get_json(self, url, **kwargs):
            assert status != 429
            raise UpstreamFetchError(url=url, reason="restricted", timeout_seconds=8.0, status_code=401)

    scraper = NaposlechScraper(http_client=FailedClient())  # type: ignore[arg-type]
    with pytest.raises(UpstreamFetchError) as error:
        asyncio.run(scraper.search(query="1984"))
    assert error.value.status_code == status


def test_search_can_use_rest_when_page_is_unavailable() -> None:
    class RestClient:
        async def get_text(self, url, **kwargs):
            raise UpstreamFetchError(url=url, reason="unavailable", timeout_seconds=8.0, status_code=503)

        async def get_json(self, url, **kwargs):
            assert url == NaposlechScraper.SEARCH_URL
            assert kwargs["params"] == {"search": "1984", "per_page": NaposlechScraper.SEARCH_PAGE_SIZE}
            return json.loads((FIXTURES_DIR / "naposlech_search_1984.json").read_text(encoding="utf-8"))

    scraper = NaposlechScraper(http_client=RestClient())  # type: ignore[arg-type]
    assert len(asyncio.run(scraper.search(query=" 1984 ", author="George Orwell"))) == 3
