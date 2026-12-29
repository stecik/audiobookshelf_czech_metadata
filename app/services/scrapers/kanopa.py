from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass

from selectolax.lexbor import LexborHTMLParser as HTMLParser, LexborNode as Node

from app.clients.http import HttpClient
from app.models import SourceBook
from app.services.scrapers.base import BaseMetadataScraper
from app.utils.text import (
    extract_year,
    first_cover_url,
    normalize_title,
    normalize_whitespace,
    parse_duration_to_minutes,
    unique_preserving_order,
)


@dataclass(frozen=True)
class KanopaSelectors:
    search_result_items: str = ".kanopa-search-results__item"
    search_title_link: str = ".kanopa-product-carousel__card-title a"
    search_cover: str = "img.kanopa-product-carousel__image"
    search_authors: str = ".kanopa-product-carousel__people--author a"
    search_narrators: str = ".kanopa-product-carousel__people--interpreter a"
    detail_title: str = ".kanopa-product-hero__title"
    detail_cover_link: str = ".kanopa-product-hero__cover-link"
    detail_cover: str = "img.kanopa-product-hero__cover-image"
    detail_description: str = ".kanopa-product-hero__specs-description"
    detail_tags: str = ".kanopa-product-hero__tag"
    detail_parameter_rows: str = ".kanopa-core-details__row"
    detail_label: str = ".kanopa-core-details__label"
    detail_value: str = ".kanopa-core-details__value"


class KanopaScraper(BaseMetadataScraper):
    source_name = "kanopa"

    BASE_URL = "https://kanopa.cz"
    SEARCH_URL = f"{BASE_URL}/"
    TITLE_LINK = re.compile(r"(?:https://(?:www\.)?kanopa\.cz)?/titul/([\w-]+)/?(?:[?#].*)?")

    def __init__(self, *, http_client: HttpClient) -> None:
        self._http_client = http_client
        self._selectors = KanopaSelectors()

    async def search(self, query: str, author: str | None = None) -> list[SourceBook]:
        # Kanopa matches the whole phrase in one field. Rank card authors in the provider.
        del author
        term = normalize_whitespace(query)
        if not term:
            return []
        html = await self._http_client.get_text(self.SEARCH_URL, params={"s": term})
        return await asyncio.to_thread(self.parse_search_results, html)

    async def enrich(self, item: SourceBook) -> SourceBook:
        html = await self._http_client.get_text(item.detail_url)
        return await asyncio.to_thread(self.parse_detail_page, html, partial=item)

    def parse_search_results(self, html: str) -> list[SourceBook]:
        tree = HTMLParser(html)
        books: dict[str, SourceBook] = {}
        selectors = self._selectors

        for item in tree.css(selectors.search_result_items):
            link = item.css_first(selectors.search_title_link)
            title = normalize_title(self._text(link))
            match = self.TITLE_LINK.fullmatch(self._attr(link, "href") or "")
            if not title or not match:
                continue

            # The same title can appear in more than one result group.
            slug = match.group(1)
            if slug in books:
                continue
            cover = item.css_first(selectors.search_cover)
            books[slug] = SourceBook(
                source=self.source_name,
                source_id=slug,
                title=title,
                detail_url=f"{self.BASE_URL}/titul/{slug}/",
                authors=self._texts(item.css(selectors.search_authors)),
                narrators=self._texts(item.css(selectors.search_narrators)),
                cover_url=first_cover_url(self.BASE_URL, [self._attr(cover, "src")]),
            )

        return list(books.values())

    def parse_detail_page(self, html: str, *, partial: SourceBook | None = None) -> SourceBook:
        tree = HTMLParser(html)
        selectors = self._selectors
        parameters = self._parse_detail_parameters(tree)
        book = partial or SourceBook(source=self.source_name, title="", detail_url="")
        title = normalize_title(self._text(tree.css_first(selectors.detail_title)))
        cover_url = first_cover_url(
            self.BASE_URL,
            [
                self._attr(tree.css_first(selectors.detail_cover_link), "href"),
                self._attr(tree.css_first(selectors.detail_cover), "src"),
            ],
        )
        series = parameters.get("Série")

        return book.model_copy(
            update={
                "title": title or book.title,
                "authors": self._split_list_value(parameters.get("Autor")) or book.authors,
                "narrators": self._split_list_value(parameters.get("Interpret")) or book.narrators,
                "publishers": self._split_list_value(parameters.get("Vydavatel")) or book.publishers,
                "published_year": self._published_year_from_parameters(parameters) or book.published_year,
                "description": self._text(tree.css_first(selectors.detail_description)) or book.description,
                "cover_url": cover_url or book.cover_url,
                "genres": self._split_list_value(parameters.get("Žánr")) or book.genres,
                "tags": self._texts(tree.css(selectors.detail_tags)) or book.tags,
                "duration_minutes": parse_duration_to_minutes(parameters.get("Délka")) or book.duration_minutes,
                "series_name": series or book.series_name,
                "series_sequence": parameters.get("Číslo v sérii") if series else book.series_sequence,
                "detail_loaded": True,
            }
        )

    def _parse_detail_parameters(self, tree: HTMLParser) -> dict[str, str]:
        parameters: dict[str, str] = {}
        for row in tree.css(self._selectors.detail_parameter_rows):
            label = self._text(row.css_first(self._selectors.detail_label))
            value = self._text(row.css_first(self._selectors.detail_value))
            if label and value:
                parameters.setdefault(label.rstrip(": "), value)
        return parameters

    def _published_year_from_parameters(self, parameters: dict[str, str]) -> str | None:
        for key in ("Rok vydání", "Datum vydání", "Vydáno"):
            year = extract_year(parameters.get(key))
            if year is not None:
                return year
        return None

    def _split_list_value(self, value: str | None) -> list[str]:
        return unique_preserving_order(value.split(",")) if value else []

    def _texts(self, nodes: list[Node]) -> list[str]:
        return unique_preserving_order(self._text(node) for node in nodes)

    def _text(self, node: Node | None) -> str | None:
        return normalize_whitespace(node.text(separator=" ", strip=True)) if node else None

    def _attr(self, node: Node | None, name: str) -> str | None:
        return normalize_whitespace(node.attributes.get(name)) if node else None
