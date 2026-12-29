from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass
from typing import Any

from selectolax.parser import HTMLParser

from app.clients.http import HttpClient
from app.clients.http import UpstreamFetchError
from app.models import SourceBook
from app.services.scrapers.base import BaseMetadataScraper
from app.utils.text import (
    extract_year,
    map_language_to_code,
    normalize_match_text,
    normalize_title,
    normalize_whitespace,
    slugify_text,
    to_absolute_url,
    unique_preserving_order,
)


@dataclass(frozen=True)
class AudiotekaSelectors:
    detail_meta_description: str = "meta[name='description']"


class AudiotekaScraper(BaseMetadataScraper):
    source_name = "audioteka"

    BASE_URL = "https://audioteka.com"
    STOREFRONT_URL = f"{BASE_URL}/cz"
    SEARCH_URL = f"{STOREFRONT_URL}/vyhledavani/"

    SEARCH_PRODUCTS_RE = re.compile(r'\\"products\\":(?P<payload>\{.*?\})\s*,\\"phrase\\":', re.S)
    DETAIL_AUDIOBOOK_RE = re.compile(r'\\"audiobook\\":(?P<payload>\{\\"name\\":.*?\})\s*,\\"currency\\":', re.S)
    DETAIL_CHUNK_RE = re.compile(r'self\.__next_f\.push\(\[1,(?=")')
    TEXT_RECORD_RE = re.compile(rb"([0-9a-f]+):T([0-9a-f]+),")

    def __init__(self, *, http_client: HttpClient) -> None:
        self._http_client = http_client
        self._selectors = AudiotekaSelectors()

    async def search(self, query: str, author: str | None = None) -> list[SourceBook]:
        phrase = self._compose_search_phrase(query=query, author=author)
        html = await self._http_client.get_text(self.SEARCH_URL, params={"phrase": phrase})
        search_results = await asyncio.to_thread(self.parse_search_results, html)
        if self._has_strong_query_match(search_results, query=query):
            return search_results

        fallback_results = await self._search_unavailable_detail_page(query=query, author=author)
        return self._merge_results(search_results, fallback_results)

    async def enrich(self, item: SourceBook) -> SourceBook:
        html = await self._http_client.get_text(item.detail_url)
        return await asyncio.to_thread(self.parse_detail_page, html, partial=item)

    def parse_search_results(self, html: str) -> list[SourceBook]:
        payload = self._extract_search_payload(html)
        if payload is None:
            return []

        books: list[SourceBook] = []
        products = payload.get("_embedded", {}).get("app:product", [])
        if not isinstance(products, list):
            return books

        for product in products:
            if not isinstance(product, dict):
                continue

            source_id = self._string(product.get("id")) or self._string(product.get("reference_id"))
            slug = self._string(product.get("slug"))
            title = normalize_title(self._string(product.get("name")))
            detail_url = to_absolute_url(self.BASE_URL, f"/cz/audiokniha/{slug}/" if slug else None)
            if source_id is None or title is None or detail_url is None:
                continue

            cover_url = to_absolute_url(self.BASE_URL, self._string(product.get("image_url")))
            authors = self._split_people(self._string(product.get("description")))

            books.append(
                SourceBook(
                    source=self.source_name,
                    source_id=source_id,
                    title=title,
                    detail_url=detail_url,
                    authors=authors,
                    cover_url=cover_url,
                    detail_loaded=False,
                )
            )

        return books

    def parse_detail_page(self, html: str, *, partial: SourceBook | None = None) -> SourceBook:
        audiobook = self._extract_detail_payload(html)

        title = partial.title if partial is not None else ""
        authors = partial.authors if partial is not None else []
        cover_url = partial.cover_url if partial is not None else None
        narrators: list[str] = []
        publishers: list[str] = []
        genres: list[str] = []
        published_year: str | None = None
        language: str | None = None
        duration_minutes: int | None = None
        description = None

        if audiobook is not None:
            title = normalize_title(self._string(audiobook.get("name"))) or title
            authors = self._embedded_names(audiobook, "app:author") or authors
            narrators = self._embedded_names(audiobook, "app:lector")
            publishers = self._embedded_names(audiobook, "app:publisher")
            genres = self._embedded_names(audiobook, "app:category")
            cover_url = to_absolute_url(self.BASE_URL, self._string(audiobook.get("image_url"))) or cover_url
            published_year = extract_year(
                self._string(audiobook.get("external_published_at"))
                or self._string(audiobook.get("published_at"))
                or self._string(audiobook.get("created_at"))
            )
            language = map_language_to_code(self._string(audiobook.get("content_language")))
            duration_minutes = self._coerce_int(audiobook.get("duration")) or self._duration_from_tracks_ms(
                audiobook.get("tracks_duration_in_ms")
            )

            description = (
                self._resolve_reference(html, audiobook.get("description"))
                or self._html_to_text(self._resolve_reference(html, audiobook.get("description_html")))
            )

        if not description:
            description = self._meta_content(HTMLParser(html), self._selectors.detail_meta_description)

        if partial is not None:
            return partial.model_copy(
                update={
                    "title": title or partial.title,
                    "authors": authors or partial.authors,
                    "narrators": narrators,
                    "publishers": publishers,
                    "published_year": published_year,
                    "description": description,
                    "cover_url": cover_url or partial.cover_url,
                    "genres": genres,
                    "language": language or partial.language,
                    "duration_minutes": duration_minutes,
                    "detail_loaded": True,
                }
            )

        identifiers = audiobook or {}
        return SourceBook(
            source=self.source_name,
            source_id=self._string(identifiers.get("id")) or self._string(identifiers.get("reference_id")) or "unknown",
            title=title,
            detail_url="",
            authors=authors,
            narrators=narrators,
            publishers=publishers,
            published_year=published_year,
            description=description,
            cover_url=cover_url,
            genres=genres,
            language=language,
            duration_minutes=duration_minutes,
            detail_loaded=True,
        )

    def _compose_search_phrase(self, *, query: str, author: str | None) -> str:
        cleaned_query = normalize_whitespace(query) or ""
        cleaned_author = normalize_whitespace(author)
        if cleaned_author is None:
            return cleaned_query
        if normalize_match_text(cleaned_author) in normalize_match_text(cleaned_query):
            return cleaned_query
        return f"{cleaned_query} {cleaned_author}"

    async def _search_unavailable_detail_page(
        self,
        *,
        query: str,
        author: str | None,
    ) -> list[SourceBook]:
        slug = slugify_text(query)
        if not slug:
            return []

        detail_url = to_absolute_url(self.BASE_URL, f"/cz/audiokniha/{slug}/")
        if detail_url is None:
            return []

        try:
            html = await self._http_client.get_text(detail_url)
        except UpstreamFetchError:
            return []

        detail = await asyncio.to_thread(self.parse_detail_page, html)
        candidate = detail.model_copy(
            update={
                "source_id": detail.source_id if detail.source_id != "unknown" else slug,
                "detail_url": detail_url,
            }
        )
        if not self._matches_detail_fallback(candidate, query=query, author=author):
            return []
        return [candidate]

    def _has_strong_query_match(self, books: list[SourceBook], *, query: str) -> bool:
        normalized_query = normalize_match_text(query)
        if not normalized_query:
            return False
        return any(
            normalize_match_text(book.title) == normalized_query
            for book in books
        )

    def _matches_detail_fallback(
        self,
        book: SourceBook,
        *,
        query: str,
        author: str | None,
    ) -> bool:
        normalized_query = normalize_match_text(query)
        normalized_title = normalize_match_text(book.title)
        if not normalized_query or normalized_title != normalized_query:
            return False

        normalized_author = normalize_match_text(author)
        if not normalized_author:
            return True

        normalized_book_authors = normalize_match_text(" ".join(book.authors))
        return bool(normalized_book_authors) and normalized_author in normalized_book_authors

    def _merge_results(
        self,
        primary: list[SourceBook],
        fallback: list[SourceBook],
    ) -> list[SourceBook]:
        if not fallback:
            return primary

        deduplicated = {
            (book.source_id, book.detail_url): book
            for book in [*primary, *fallback]
        }
        return list(deduplicated.values())

    def _extract_search_payload(self, html: str) -> dict[str, Any] | None:
        match = self.SEARCH_PRODUCTS_RE.search(html)
        if match is None:
            return None
        return self._decode_embedded_json(match.group("payload"))

    def _extract_detail_payload(self, html: str) -> dict[str, Any] | None:
        match = self.DETAIL_AUDIOBOOK_RE.search(html)
        if match is None:
            return None
        return self._decode_embedded_json(match.group("payload"))

    def _decode_embedded_json(self, payload: str) -> dict[str, Any] | None:
        try:
            decoded = json.loads(f'"{payload}"')
            value = json.loads(decoded)
        except json.JSONDecodeError:
            try:
                value = json.loads(payload)
            except json.JSONDecodeError:
                return None

        if not isinstance(value, dict):
            return None
        return value

    def _resolve_reference(self, html: str, raw_reference: object) -> str | None:
        reference = self._string(raw_reference)
        if reference is None:
            return None
        if not reference.startswith("$"):
            return reference

        # Flight text records can share a script with other records or span
        # several scripts. Their hexadecimal length counts UTF-8 bytes.
        decoder = json.JSONDecoder()
        chunks = []
        try:
            for match in self.DETAIL_CHUNK_RE.finditer(html):
                chunk, _ = decoder.raw_decode(html, match.end())
                chunks.append(chunk.encode("utf-8"))
            stream = b"".join(chunks)
            target = reference[1:].encode("utf-8")
            offset = 0
            while offset < len(stream):
                header = self.TEXT_RECORD_RE.match(stream, offset)
                if header is None:
                    newline = stream.find(b"\n", offset)
                    if newline < 0:
                        break
                    offset = newline + 1
                    continue
                offset = header.end() + int(header[2], 16)
                if offset > len(stream):
                    return None
                if header[1] == target:
                    return normalize_whitespace(stream[header.end():offset].decode("utf-8"))
        except (json.JSONDecodeError, UnicodeError):
            return None
        return None

    def _embedded_names(self, audiobook: dict[str, Any], relation: str) -> list[str]:
        embedded = audiobook.get("_embedded", {})
        if not isinstance(embedded, dict):
            return []
        items = embedded.get(relation, [])
        if not isinstance(items, list):
            return []
        return unique_preserving_order(
            item.get("name") for item in items if isinstance(item, dict)
        )

    def _split_people(self, value: str | None) -> list[str]:
        if value is None:
            return []
        return unique_preserving_order(part.strip() for part in value.split(","))

    def _meta_content(self, tree: HTMLParser, selector: str) -> str | None:
        node = tree.css_first(selector)
        if node is None:
            return None
        return normalize_whitespace(node.attributes.get("content"))

    def _html_to_text(self, html_fragment: str | None) -> str | None:
        normalized = normalize_whitespace(html_fragment)
        if normalized is None:
            return None
        fragment = HTMLParser(f"<div>{normalized}</div>")
        try:
            text = fragment.text(separator=" ", strip=True)
        except TypeError:
            text = fragment.text()
        return normalize_whitespace(text)

    def _duration_from_tracks_ms(self, value: object) -> int | None:
        tracks_duration_ms = self._coerce_int(value)
        if tracks_duration_ms is None:
            return None
        return max(1, round(tracks_duration_ms / 60000))

    def _coerce_int(self, value: object) -> int | None:
        if isinstance(value, bool) or value is None:
            return None
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(value)
        normalized = self._string(value)
        if normalized is None:
            return None
        try:
            return int(normalized)
        except ValueError:
            return None

    def _string(self, value: object) -> str | None:
        if value is None:
            return None
        return normalize_whitespace(str(value))
