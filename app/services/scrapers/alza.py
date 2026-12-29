from __future__ import annotations

import asyncio
import re
from collections.abc import Callable
from dataclasses import dataclass
from html import unescape

from selectolax.lexbor import LexborHTMLParser as HTMLParser, LexborNode as Node

from app.clients.http import HttpClient, UpstreamFetchError
from app.models import SourceBook
from app.services.scrapers.base import BaseMetadataScraper
from app.utils.text import (
    extract_year,
    map_language_to_code,
    normalize_match_text,
    normalize_title,
    normalize_whitespace,
    parse_duration_to_minutes,
    to_absolute_url,
    unique_preserving_order,
)


@dataclass(frozen=True)
class AlzaPatterns:
    product_href: re.Pattern[str] = re.compile(
        r"(?P<href>/media/[^\"'#?\s>]+-d(?P<product_id>\d+)\.htm)(?=[?#]|$)",
        re.IGNORECASE,
    )
    author_segment: re.Pattern[str] = re.compile(
        r"(?:^|[,-]\s*)autor\s+(?P<value>.+?)(?=(?:,\s*čte\b)|(?:,\s*\d)|$)",
        re.IGNORECASE,
    )
    narrator_segment: re.Pattern[str] = re.compile(
        r"(?:^|[,-]\s*)čte\s+(?P<value>.+?)(?=(?:,\s*\d)|$)",
        re.IGNORECASE,
    )
    leading_medium: re.Pattern[str] = re.compile(
        r"^Audiokniha(?:\s+(?:MP3|na\s+CD|ke\s+stažení))?\s*",
        re.IGNORECASE,
    )
    title_suffix: re.Pattern[str] = re.compile(
        r"\s*[|\-]\s*Audiokniha(?:\s+MP3|\s+na\s+CD|\s+ke\s+stažení)?(?:\s+na\s+Alza\.cz)?\s*$",
        re.IGNORECASE,
    )
    title_author_suffix: re.Pattern[str] = re.compile(
        r"\s*-\s*(?P<author>[^|]+?)\s*[|]\s*Audiokniha",
        re.IGNORECASE,
    )
    price_like: re.Pattern[str] = re.compile(r"^\d[\d\s]*,-$")


class AlzaScraper(BaseMetadataScraper):
    source_name = "alza"

    BASE_URL = "https://www.alza.cz"
    MOBILE_BASE_URL = "https://m.alza.cz"
    SEARCH_URL = f"{BASE_URL}/search.htm"
    MOBILE_SEARCH_URL = f"{MOBILE_BASE_URL}/search.htm"
    REQUEST_HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36"
        ),
        "Accept": (
            "text/html,application/xhtml+xml,application/xml;q=0.9,"
            "image/avif,image/webp,*/*;q=0.8"
        ),
        "Accept-Language": "cs-CZ,cs;q=0.9,en;q=0.6",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
    }

    def __init__(self, *, http_client: HttpClient) -> None:
        self._http_client = http_client
        self._patterns = AlzaPatterns()

    async def search(self, query: str, author: str | None = None) -> list[SourceBook]:
        search_query = self._compose_search_query(query=query, author=author)
        return await self._fetch(
            self.SEARCH_URL, self._parse_search_page, params={"exps": search_query}
        )

    async def enrich(self, item: SourceBook) -> SourceBook:
        def parse(html: str, _mobile: bool) -> SourceBook | None:
            enriched = self.parse_detail_page(html, partial=item)
            return enriched if enriched.detail_loaded else None

        return await self._fetch(item.detail_url, parse)

    async def _fetch[T](
        self,
        url: str,
        parse: Callable[[str, bool], T | None],
        *,
        params: dict[str, str] | None = None,
    ) -> T:
        # A mobile search already selected the mobile host for its details.
        blocked: UpstreamFetchError | None = None
        for target in unique_preserving_order([url, self._mobile_url(url)]):
            try:
                html = await self._http_client.get_text(
                    target, params=params, extra_headers=self.REQUEST_HEADERS
                )
            except UpstreamFetchError as exc:
                if exc.status_code != 403:
                    raise
                blocked = exc
                continue
            if self._looks_like_challenge_page(html):
                if blocked is None:
                    blocked = UpstreamFetchError(
                        url=target,
                        reason="alza returned an anti-bot challenge page",
                        timeout_seconds=self._http_client.timeout_seconds,
                    )
                continue
            result = await asyncio.to_thread(parse, html, target.startswith(self.MOBILE_BASE_URL))
            if result is not None:
                return result

        if blocked:
            raise blocked
        raise UpstreamFetchError(
            url=url,
            reason="unrecognized Alza response",
            timeout_seconds=self._http_client.timeout_seconds,
        )

    def parse_search_results(self, html: str) -> list[SourceBook]:
        return self._parse_search_page(html, mobile=False) or []

    def _parse_search_page(self, html: str, mobile: bool) -> list[SourceBook] | None:
        tree = HTMLParser(html)
        if tree.css_first(".phase-not-found-info") is not None:
            return []
        books: list[SourceBook] = []
        seen_ids: set[str] = set()
        recognized = False

        # Scan each card once. Walking up from every non-audio product link
        # repeatedly scanned the complete result list on mixed search pages.
        for card in tree.css(".fb, .js-box.item, article.product"):
            anchor = card.css_first("a.name, a.item__link-top, article.product > a")
            if anchor is None:
                continue
            summary = card.css_first(".Description, .item__nameext")
            metadata = self._text(summary)
            if summary is None and card.tag == "article":
                metadata = self._text(card.css_first("div"))
            if not metadata:
                continue
            if not metadata.lower().startswith("audiokniha"):
                recognized = True
                continue
            detail_url = self._normalize_detail_url(self._attr(anchor, "href"))
            is_mobile_card = "item__link-top" in (self._attr(anchor, "class") or "").split()
            name = anchor.css_first(".item__name") if is_mobile_card else anchor
            title = self._clean_title(self._text(name))
            source_id = self._extract_product_id(detail_url)
            if not detail_url or not source_id or not title or source_id in seen_ids:
                continue

            authors, narrators, description, duration_minutes = self._parse_card_metadata(metadata)
            if mobile:
                detail_url = self._mobile_url(detail_url)

            books.append(
                SourceBook(
                    source=self.source_name,
                    source_id=source_id,
                    title=title,
                    detail_url=detail_url,
                    authors=authors,
                    narrators=narrators,
                    description=description,
                    duration_minutes=duration_minutes,
                    detail_loaded=False,
                )
            )
            seen_ids.add(source_id)

        return books if books or recognized else None

    def parse_detail_page(self, html: str, *, partial: SourceBook | None = None) -> SourceBook:
        tree = HTMLParser(html)
        tree.strip_tags(["script", "style", "svg", "noscript"])
        lines = self._lines(tree.body or tree.html)
        # Both layouts repeat some fields, with the exact duration before
        # the rounded one. Prefer the first explicit value over navigation.
        parameters: dict[str, str] = {}
        for node in tree.css("[data-parameter-name][data-parameter-value]"):
            label = self._attr(node, "data-parameter-name")
            value = self._attr(node, "data-parameter-value")
            if label and value:
                parameters.setdefault(label, value)

        def field(label: str) -> str | None:
            return parameters.get(label) or self._value_for_label(lines, label)

        title = self._clean_title(self._text(tree.css_first("h1"))) or self._title_from_meta(tree)
        authors = self._split_people(field("Autor"))
        narrators = unique_preserving_order(
            name for label in ("Interpret", "Čte") for name in self._split_people(field(label))
        )
        publisher = self._extract_publisher(lines)
        language = (
            map_language_to_code(field("Jazyk"))
            or map_language_to_code(self._first_matching_line(lines, "česky"))
        )
        published_year = extract_year(field("Rok vydání"))
        duration_minutes = parse_duration_to_minutes(
            field("Délka") or self._first_matching_line(lines, "hod")
        )
        categories = parameters.get("Kategorie") if "Všechny kategorie" in lines else field("Kategorie")
        genres = self._extract_genres(categories)
        description = self._meta_description(tree) or self._extract_description(
            tree,
            lines,
            title=title,
        )
        cover_url = self._meta_content(tree, "meta[property='og:image']") or self._meta_content(
            tree,
            "meta[name='og:image']",
        )

        update = {
            "title": title or (partial.title if partial else ""),
            "authors": authors or (partial.authors if partial else []),
            "narrators": narrators or (partial.narrators if partial else []),
            "publishers": [publisher] if publisher else (partial.publishers if partial else []),
            "published_year": published_year or (partial.published_year if partial else None),
            "description": description or (partial.description if partial else None),
            "cover_url": cover_url or (partial.cover_url if partial else None),
            "genres": genres or (partial.genres if partial else []),
            "language": language or (partial.language if partial else None),
            "duration_minutes": duration_minutes or (partial.duration_minutes if partial else None),
            "detail_loaded": True,
        }

        if partial is not None:
            if not any((
                authors, narrators, publisher, description, cover_url, genres,
                language, duration_minutes, published_year,
            )):
                return partial
            return partial.model_copy(update=update)

        return SourceBook(
            source=self.source_name,
            source_id=self._extract_product_id(self._canonical_url_from_meta(tree)) or "unknown",
            title=update["title"],
            detail_url=self._canonical_url_from_meta(tree) or "",
            authors=update["authors"],
            narrators=update["narrators"],
            publishers=update["publishers"],
            published_year=update["published_year"],
            description=update["description"],
            cover_url=update["cover_url"],
            genres=update["genres"],
            language=update["language"],
            duration_minutes=update["duration_minutes"],
            detail_loaded=True,
        )

    def _compose_search_query(self, *, query: str, author: str | None) -> str:
        cleaned_query = normalize_whitespace(query) or ""
        cleaned_author = normalize_whitespace(author)
        if cleaned_author is None:
            return cleaned_query
        if normalize_match_text(cleaned_author) in normalize_match_text(cleaned_query):
            return cleaned_query
        return f"{cleaned_query} {cleaned_author}"

    def _parse_card_metadata(self, line: str) -> tuple[list[str], list[str], str | None, int | None]:
        normalized = normalize_whitespace(line) or ""
        details = self._patterns.leading_medium.sub("", normalized).lstrip("- ").strip()

        description: str | None = None
        if " - autor " in details.lower():
            marker_index = details.lower().index(" - autor ")
            description = normalize_whitespace(details[:marker_index])
            details = normalize_whitespace(details[marker_index + 3 :]) or details
        elif ", čte" in details.lower() and " - " in details and not details.lower().startswith("autor "):
            description, details = details.rsplit(" - ", 1)

        credits = re.split(
            r",\s*režie\b|\s+a mnozí další\b",
            details, maxsplit=1, flags=re.I,
        )[0]
        authors_value = self._matched_value(self._patterns.author_segment, credits)
        narrators_value = self._matched_value(self._patterns.narrator_segment, credits)

        if authors_value is None and narrators_value is not None and ", čte" in details.lower():
            authors_value = normalize_whitespace(re.split(r", čte", credits, maxsplit=1, flags=re.I)[0])

        authors = self._split_people(authors_value)
        narrators = self._split_people(narrators_value)
        duration_minutes = parse_duration_to_minutes(details)
        return authors, narrators, description, duration_minutes

    def _extract_publisher(self, lines: list[str]) -> str | None:
        for line in lines:
            normalized = normalize_whitespace(line)
            if normalized is None:
                continue
            if normalized.startswith("Vše od "):
                return normalize_whitespace(normalized.removeprefix("Vše od "))

        manufacturer_index = self._index_of(lines, "Informace o výrobci")
        if manufacturer_index is None or manufacturer_index + 1 >= len(lines):
            return None

        manufacturer_line = normalize_whitespace(lines[manufacturer_index + 1])
        if manufacturer_line is None:
            return None
        return normalize_whitespace(manufacturer_line.split(",", 1)[0])

    def _extract_genres(self, raw_categories: str | None) -> list[str]:
        if raw_categories is None:
            return []

        genres = unique_preserving_order(segment.strip() for segment in re.split(r",|»", raw_categories))
        return [genre for genre in genres if normalize_match_text(genre) != "audioknihy"]

    def _extract_description(self, tree: HTMLParser, lines: list[str], *, title: str | None) -> str | None:
        paragraphs = self._description_paragraphs(tree)
        paragraph_candidates = [
            paragraph
            for paragraph in paragraphs
            if self._is_description_line(paragraph)
        ]
        if paragraph_candidates:
            return normalize_whitespace(" ".join(paragraph_candidates))

        if title is None:
            return None

        title_index = self._index_of(lines, title)
        if title_index is None:
            return None

        description_lines: list[str] = []
        stop_markers = {
            "Parametry a specifikace",
            "Historie cen",
            "Informace o výrobci",
            "Další nabídky",
            "Související kategorie",
            "Zobrazit další",
        }
        for line in lines[title_index + 1 :]:
            normalized = normalize_whitespace(line)
            if normalized is None:
                continue
            if normalized in stop_markers:
                break
            if not self._is_description_line(normalized):
                continue
            description_lines.append(normalized)

        if not description_lines:
            return None

        return normalize_whitespace(" ".join(description_lines))

    def _meta_description(self, tree: HTMLParser) -> str | None:
        candidates = [
            self._meta_content(tree, "meta[property='og:description']"),
            self._meta_content(tree, "meta[name='og:description']"),
            self._meta_content(tree, "meta[property='twitter:description']"),
            self._meta_content(tree, "meta[name='twitter:description']"),
        ]
        for candidate in candidates:
            if self._is_description_line(candidate):
                return candidate
        return None

    def _description_paragraphs(self, tree: HTMLParser) -> list[str]:
        selectors = (
            "#descriptionContent p",
            "#descriptionContent li",
            ".popis__content p",
            ".popis__content li",
            "#description p",
            "#description li",
        )
        return unique_preserving_order(
            self._text(node)
            for selector in selectors
            for node in tree.css(selector)
        )

    def _value_for_label(self, lines: list[str], label: str) -> str | None:
        normalized_label = normalize_match_text(label)
        known_labels = {
            normalize_match_text(value)
            for value in [
                "Autor",
                "Interpret",
                "Čte",
                "Jazyk",
                "Délka",
                "Rok vydání",
                "Kategorie",
            ]
        }

        for index, line in enumerate(lines):
            normalized_line = normalize_whitespace(line)
            if normalized_line is None:
                continue
            match_text = normalize_match_text(normalized_line)
            if match_text.startswith(f"{normalized_label} "):
                return normalize_whitespace(normalized_line[len(label) :].lstrip(" :"))
            if match_text == normalized_label and index + 1 < len(lines):
                next_line = normalize_whitespace(lines[index + 1])
                if next_line is None or normalize_match_text(next_line) in known_labels:
                    continue
                return next_line

        return None

    def _title_from_meta(self, tree: HTMLParser) -> str | None:
        raw_title = (
            self._meta_content(tree, "meta[property='og:title']")
            or self._meta_content(tree, "meta[name='og:title']")
            or self._text(tree.css_first("title"))
        )
        normalized = normalize_whitespace(raw_title)
        if normalized is None:
            return None

        title = self._patterns.title_suffix.sub("", normalized)
        title = self._patterns.title_author_suffix.sub("", title)
        return self._clean_title(title)

    def _canonical_url_from_meta(self, tree: HTMLParser) -> str | None:
        return self._meta_content(tree, "meta[property='og:url']") or self._meta_content(
            tree,
            "link[rel='canonical']",
            attr="href",
        )

    def _meta_content(self, tree: HTMLParser, selector: str, *, attr: str = "content") -> str | None:
        value = self._attr(tree.css_first(selector), attr)
        if value is None:
            return None
        return normalize_whitespace(unescape(value))

    def _normalize_detail_url(self, href: str | None) -> str | None:
        normalized_href = normalize_whitespace(href)
        if normalized_href is None:
            return None
        match = self._patterns.product_href.search(normalized_href)
        if match is None:
            return None
        return to_absolute_url(self.BASE_URL, match.group("href"))

    def _extract_product_id(self, detail_url: str | None) -> str | None:
        normalized_url = normalize_whitespace(detail_url)
        if normalized_url is None:
            return None
        match = self._patterns.product_href.search(normalized_url)
        if match is None:
            return None
        return match.group("product_id")

    def _clean_title(self, value: str | None) -> str | None:
        normalized = normalize_title(value)
        if normalized is None:
            return None
        cleaned = self._patterns.title_suffix.sub("", normalized)
        cleaned = self._patterns.title_author_suffix.sub("", cleaned)
        return normalize_title(cleaned)

    def _mobile_url(self, url: str) -> str:
        return url.replace(self.BASE_URL, self.MOBILE_BASE_URL, 1)

    def _looks_like_challenge_page(self, html: str) -> bool:
        normalized = html.lower()
        return (
            "just a moment..." in normalized
            or "please confirm you are human" in normalized
            or "enable javascript and cookies to continue" in normalized
            or "_cf_chl_opt" in normalized
        )

    def _split_people(self, value: str | None) -> list[str]:
        normalized = normalize_whitespace(value)
        if normalized is None:
            return []
        normalized = re.sub(r"\s+\d+\s*(?:hod|min).*$", "", normalized, flags=re.IGNORECASE)
        return unique_preserving_order(
            part.strip()
            for part in re.split(r"\s*,\s*|\s+a\s+", normalized)
            if not part.strip().endswith(("...", "…"))
            and normalize_match_text(part) not in {"cesky", "slovensky", "anglicky", "nemecky"}
        )

    def _matched_value(self, pattern: re.Pattern[str], text: str) -> str | None:
        match = pattern.search(text)
        if match is None:
            return None
        return normalize_whitespace(match.group("value"))

    def _first_matching_line(self, lines: list[str], needle: str) -> str | None:
        normalized_needle = normalize_match_text(needle)
        for line in lines:
            normalized = normalize_whitespace(line)
            if normalized is None:
                continue
            if normalized_needle in normalize_match_text(normalized):
                return normalized
        return None

    def _index_of(self, lines: list[str], needle: str) -> int | None:
        normalized_needle = normalize_match_text(needle)
        for index, line in enumerate(lines):
            if normalize_match_text(line) == normalized_needle:
                return index
        return None

    def _is_description_line(self, value: str | None) -> bool:
        normalized = normalize_whitespace(value)
        if normalized is None:
            return False
        if len(normalized) < 50:
            return False
        if normalized.startswith(("{", "[")):
            return False
        if self._patterns.price_like.match(normalized):
            return False
        normalized_match = normalize_match_text(normalized)
        if "cookies" in normalized_match:
            return False
        if '"@context"' in normalized or "schema.org" in normalized:
            return False

        blocked_prefixes = (
            "Autor",
            "Interpret",
            "Čte",
            "Jazyk",
            "Délka",
            "Rok vydání",
            "Kategorie",
            "Vše od ",
            "Poslechněte si",
            "Koupit",
            "Do košíku",
            "Na objednávku",
            "Sdílet",
            "Informace o výrobci",
        )
        return not normalized.startswith(blocked_prefixes)

    def _lines(self, node: Node | None) -> list[str]:
        if node is None:
            return []
        try:
            text = node.text(separator="\n", strip=True)
        except TypeError:
            text = node.text()

        lines: list[str] = []
        for raw_line in text.replace("\r", "").split("\n"):
            normalized = normalize_whitespace(raw_line)
            if normalized is not None:
                lines.append(normalized)
        return lines

    def _text(self, node: Node | None) -> str | None:
        if node is None:
            return None
        try:
            text = node.text(separator=" ", strip=True)
        except TypeError:
            text = node.text()
        return normalize_whitespace(text)

    def _attr(self, node: Node | None, name: str) -> str | None:
        if node is None:
            return None
        return normalize_whitespace(node.attributes.get(name))
