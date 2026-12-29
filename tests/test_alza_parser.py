from __future__ import annotations

import asyncio
from pathlib import Path
import pytest

from app.clients.http import UpstreamFetchError
from app.services.scrapers.alza import AlzaScraper


FIXTURES_DIR = Path(__file__).parent / "fixtures"


class DummyHttpClient:
    async def get_text(self, *args, **kwargs) -> str:
        raise AssertionError("Network access is not expected in parser tests")


class RecordingHttpClient:
    def __init__(self, responses: dict[str, str | int]) -> None:
        self.responses = responses
        self.calls = []

    async def get_text(self, url: str, *args, **kwargs) -> str:
        self.calls.append((url, kwargs.get("params")))
        assert kwargs["extra_headers"] == AlzaScraper.REQUEST_HEADERS
        response = self.responses[url]
        if isinstance(response, int):
            raise UpstreamFetchError(
                url=url, reason=f"HTTP {response}", status_code=response, timeout_seconds=1
            )
        return response

    @property
    def timeout_seconds(self) -> float:
        return 1.0


def build_scraper() -> AlzaScraper:
    return AlzaScraper(http_client=DummyHttpClient())  # type: ignore[arg-type]


def test_parse_search_results_fixture_extracts_alza_products() -> None:
    html = (FIXTURES_DIR / "alza_search_1984.html").read_text(encoding="utf-8")

    results = build_scraper().parse_search_results(html)

    assert len(results) == 2
    assert results[0].source_id == "403933"
    assert results[0].title == "1984"
    assert results[0].authors == ["George Orwell"]
    assert results[0].narrators == ["Jaromír Meduna", "Jitka Moučková", "Jan Vondráček"]
    assert results[0].description == "Dystopický román"
    assert results[0].duration_minutes == 711
    assert results[0].detail_url == "https://www.alza.cz/media/1984-d403933.htm"


def test_parse_detail_page_fixture_extracts_enriched_metadata() -> None:
    search_html = (FIXTURES_DIR / "alza_search_1984.html").read_text(encoding="utf-8")
    detail_html = (FIXTURES_DIR / "alza_detail_1984.html").read_text(encoding="utf-8")
    scraper = build_scraper()
    partial = scraper.parse_search_results(search_html)[0]

    enriched = scraper.parse_detail_page(detail_html, partial=partial)

    assert enriched.title == "1984"
    assert enriched.authors == ["George Orwell"]
    assert enriched.narrators == ["Veronika Freimanová", "Martin Stránský"]
    assert enriched.publishers == ["Radioservis"]
    assert enriched.published_year == "2021"
    assert enriched.language == "cs"
    assert enriched.duration_minutes == 715
    assert enriched.genres == ["Klasická díla", "Zahraniční literatura"]
    assert enriched.cover_url == "https://cdn.alza.cz/ImgW.ashx?fd=f3&cd=AK1C638"
    assert enriched.description is not None
    assert "Velký bratr" in enriched.description
    assert enriched.detail_loaded is True


def test_parse_detail_page_prefers_open_graph_description_over_noisy_content() -> None:
    html = """
    <html lang="cs">
      <head>
        <meta property="og:url" content="https://www.alza.cz/media/1984-d6308258.htm" />
        <meta name="og:description" content="Antiutopický román George Orwella 1984 v novém audioknižním zpracování&nbsp;Byl jasný, studený dubnový den." />
      </head>
      <body>
        <main>
          <h1>1984</h1>
          <div id="description">
            <div class="popis__content" id="descriptionContent"></div>
          </div>
          <p>{"@context":"https://schema.org","description":"json noise"}</p>
          <p>AudioStory s.r.o., 16000 Praha 6, info@example.cz</p>
        </main>
      </body>
    </html>
    """

    parsed = build_scraper().parse_detail_page(html)

    assert (
        parsed.description
        == "Antiutopický román George Orwella 1984 v novém audioknižním zpracování Byl jasný, studený dubnový den."
    )


MOBILE_SEARCH = """
<div class="js-box item">
  <a class="item__link-top ajax js-box-link" href="/media/1984-d6308258.htm?o=4">
    <div class="item__main">
      <div class="item__name">1984</div>
      <div class="item__rating">5 7×</div><span>329,-</span>
      <div class="item__availability">Ihned ke stažení a poslechu</div>
    </div>
  </a>
  <a class="item__link-bottom ajax js-box-link" href="/media/1984-d6308258.htm?o=4">
    <div class="item__nameext">Audiokniha MP3 - autor George Orwell, čte Jan Vondráček, česky</div>
  </a>
</div>
"""
MOBILE_DETAIL = """
<h1>1984</h1>
<div>Podrobnosti</div><div>Recenze</div>
<div>Kategorie</div><div>Nejprodávanější, nejlepší audioknihy</div>
<div>Všechny kategorie</div><div>Podrobnosti</div><div>Audio</div>
<div class="parameter js-param" data-parameter-name="Délka" data-parameter-value="11:51:26">
  <span class="name">Délka</span><span class="value">11:51:26</span>
</div>
<div>Podrobnosti</div>
<div class="parameter js-param" data-parameter-name="Rok vydání" data-parameter-value="2021"></div>
<div class="parameter js-param" data-parameter-name="Délka" data-parameter-value="12 h"></div>
<div class="parameter js-param" data-parameter-name="Kategorie" data-parameter-value="Fantasy a sci-fi, Klasická díla">
  <span class="name">Kategorie</span><span class="value">Fantasy a sci-fi, Klasická díla</span>
</div>
<div class="parameter js-param" data-parameter-name="Jazyk" data-parameter-value="Česky"></div>
"""
DESKTOP_SEARCH = """
<div class="fb">
  <a class="name browsinglink js-box-link" href="/media/1984-d6308258.htm?o=2">1984</a>
  <div class="Description">Audiokniha MP3 - Dystopický román. - George Orwell, čte Jiří Ornest,
    Luděk Munzar a mnozí další, režie Karel Weinlich, 5hod. 10min.</div>
</div>
"""
DETAIL = "https://www.alza.cz/media/1984-d6308258.htm"
MOBILE_URL = "https://m.alza.cz/media/1984-d6308258.htm"


def test_search_uses_mobile_after_http_403_and_avoids_blocked_desktop_for_detail() -> None:
    http_client = RecordingHttpClient({
        AlzaScraper.SEARCH_URL: 403,
        AlzaScraper.MOBILE_SEARCH_URL: MOBILE_SEARCH,
        MOBILE_URL: MOBILE_DETAIL,
    })
    scraper = AlzaScraper(http_client=http_client)  # type: ignore[arg-type]

    async def run():
        (book,) = await scraper.search(query="1984", author="George Orwell")
        assert book.title == "1984" and book.source_id == "6308258"
        assert book.narrators == ["Jan Vondráček"]
        return await scraper.enrich(book)

    book = asyncio.run(run())
    assert book.authors == ["George Orwell"]
    assert book.genres == ["Fantasy a sci-fi", "Klasická díla"]
    assert book.duration_minutes == 711
    assert book.language == "cs"
    assert book.published_year == "2021"
    params = {"exps": "1984 George Orwell"}
    assert http_client.calls == [
        (scraper.SEARCH_URL, params), (scraper.MOBILE_SEARCH_URL, params), (MOBILE_URL, None)
    ]


def test_detail_http_403_tries_mobile_once_and_preserves_identity() -> None:
    client = RecordingHttpClient({DETAIL: 403, MOBILE_URL: MOBILE_DETAIL})
    scraper = AlzaScraper(http_client=client)  # type: ignore[arg-type]
    (card,) = scraper.parse_search_results(DESKTOP_SEARCH)
    enriched = asyncio.run(scraper.enrich(card))
    assert enriched.detail_url == DETAIL
    assert enriched.genres == ["Fantasy a sci-fi", "Klasická díla"]
    assert [url for url, _ in client.calls] == [DETAIL, MOBILE_URL]


def test_desktop_skips_non_audio_and_deduplicates_position_links() -> None:
    paper = DESKTOP_SEARCH.replace("6308258", "6242129").replace("Audiokniha MP3", "Kniha")
    (book,) = build_scraper().parse_search_results(
        paper + DESKTOP_SEARCH + DESKTOP_SEARCH.replace("?o=2", "?o=7")
    )
    assert book.authors == ["George Orwell"]
    assert book.description == "Dystopický román."
    assert book.narrators == ["Jiří Ornest", "Luděk Munzar"]
    assert book.duration_minutes == 310
    assert book.detail_url == DETAIL


def test_mobile_truncated_names_are_not_credits() -> None:
    html = MOBILE_SEARCH.replace("George Orwell, čte Jan Vondráček, česky", "George...")
    (book,) = build_scraper().parse_search_results(html)
    assert book.title == "1984"
    assert book.authors == []


def test_mobile_without_name_does_not_use_price_as_title() -> None:
    html = MOBILE_SEARCH.replace('<div class="item__name">1984</div>', '')
    assert build_scraper().parse_search_results(html) == []


def test_non_audio_results_do_not_trigger_a_second_request() -> None:
    html = DESKTOP_SEARCH.replace("Audiokniha MP3", "Elektronická kniha")
    client = RecordingHttpClient({AlzaScraper.SEARCH_URL: html})
    scraper = AlzaScraper(http_client=client)  # type: ignore[arg-type]
    assert asyncio.run(scraper.search("1984")) == []
    assert len(client.calls) == 1


def test_legacy_non_audio_card_is_a_valid_empty_result() -> None:
    html = """
    <article class="product">
      <a href="/media/sluchatka-d123456.htm">Sluchátka</a>
      <div>Bezdrátová sluchátka</div>
    </article>
    """
    client = RecordingHttpClient({AlzaScraper.SEARCH_URL: html})
    scraper = AlzaScraper(http_client=client)  # type: ignore[arg-type]
    assert asyncio.run(scraper.search("Sluchátka")) == []
    assert len(client.calls) == 1


@pytest.mark.parametrize("credits", [
    "autor George Orwell, čte Jan Vondráček, německy",
    "autor George Orwell, česky, čte Jan Vondráček",
])
def test_language_does_not_replace_or_join_credits(credits: str) -> None:
    html = MOBILE_SEARCH.replace("autor George Orwell, čte Jan Vondráček, česky", credits)
    (book,) = build_scraper().parse_search_results(html)
    assert book.authors == ["George Orwell"]
    assert book.narrators == ["Jan Vondráček"]


def test_partial_parameter_list_keeps_visible_credits_and_names() -> None:
    html = """
    <h1>1984</h1>
    <div data-parameter-name="Délka" data-parameter-value="11:51:26"></div>
    <div>Autor: George Orwell</div><div>Čte: Jan Český</div>
    """
    book = build_scraper().parse_detail_page(html)
    assert book.authors == ["George Orwell"]
    assert book.narrators == ["Jan Český"]


def test_detail_merges_distinct_narrators_from_both_labels() -> None:
    html = """
    <h1>1984</h1>
    <div>Interpret: Jan Vondráček</div>
    <div data-parameter-name="Čte" data-parameter-value="Jan Vondráček, Jitka Moučková"></div>
    """
    assert build_scraper().parse_detail_page(html).narrators == ["Jan Vondráček", "Jitka Moučková"]


def test_empty_detail_does_not_reuse_card_description_as_a_detail_signal() -> None:
    client = RecordingHttpClient({DETAIL: "<h1>Chyba</h1>", MOBILE_URL: MOBILE_DETAIL})
    scraper = AlzaScraper(http_client=client)  # type: ignore[arg-type]
    (card,) = scraper.parse_search_results(DESKTOP_SEARCH)
    book = asyncio.run(scraper.enrich(card))
    assert book.title == "1984" and book.published_year == "2021"
    assert book.description == card.description


def test_desktop_challenge_with_success_status_uses_mobile() -> None:
    client = RecordingHttpClient({
        AlzaScraper.SEARCH_URL: "<h1>Please confirm you are human.</h1>",
        AlzaScraper.MOBILE_SEARCH_URL: MOBILE_SEARCH,
    })
    scraper = AlzaScraper(http_client=client)  # type: ignore[arg-type]
    (book,) = asyncio.run(scraper.search("1984"))
    assert book.title == "1984" and book.detail_url == MOBILE_URL


def test_no_matches_is_not_an_upstream_failure() -> None:
    html = '<span class="phase-not-found-info">Ať hledám jak hledám, nic jsem nenašel.</span>'
    client = RecordingHttpClient({AlzaScraper.SEARCH_URL: html})
    scraper = AlzaScraper(http_client=client)  # type: ignore[arg-type]
    assert asyncio.run(scraper.search("nenalezeno")) == []
    assert len(client.calls) == 1


@pytest.mark.parametrize("desktop,mobile,status,count", [
    (403, 403, 403, 2),
    (403, "<h1>Please confirm you are human.</h1>", 403, 2),
    (429, MOBILE_SEARCH, 429, 1),
    (503, MOBILE_SEARCH, 503, 1),
])
def test_unavailable_storefront_preserves_status(desktop, mobile, status, count) -> None:
    client = RecordingHttpClient({AlzaScraper.SEARCH_URL: desktop, AlzaScraper.MOBILE_SEARCH_URL: mobile})
    scraper = AlzaScraper(http_client=client)  # type: ignore[arg-type]
    with pytest.raises(UpstreamFetchError) as error:
        asyncio.run(scraper.search("1984"))
    assert error.value.status_code == status
    assert len(client.calls) == count
