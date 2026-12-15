---
name: test-provider
description: "Psát jednotkové testy rankingu a normalizace i integrační testy souběhu scraperů, limitů detailů, timeoutů a částečných selhání."
---

# Testování provideru

Pro test hranice nastav `detail_enrichment_limit` přímo v konstruktoru služby. `Settings.from_env()` tento limit nyní z prostředí nenačítá.

- Pro skóre a filtr použij `tests/test_ranking.py` a `tests/test_provider_ranking.py`. Vytvoř malé `SourceBook` s odlišnými identifikátory. Ověř pořadí i vyřazené výsledky. Izoluj vliv jazyka, diakritiky, interpunkce a autora. Zahrň přesný titul s nesprávným autorem proti silné shodě titulu se správným autorem.
- Pro integraci použij skutečný `MetadataProviderService` a `AudiobookshelfNormalizer`, falešné `BaseMetadataScraper` a `asyncio.run`. Zkontroluj `matches` po druhém filtrování, spojení autorů, minuty a `matchConfidence` v rozsahu 0 až 1. Deduplikuje se podle dvojice `(source, source_id)`.
- Pro paralelismus nech dvě hledání signalizovat start přes `asyncio.Event` a počkat na druhé s omezeným čekáním. Vyhni se těsným limitům na celkový čas. Počítej volání `enrich` pro více kandidátů než limit, již načtený detail a duplicity. Limit platí na pozice po prvním filtrování před deduplikací.
- Odliš úspěch jiného zdroje při `UpstreamFetchError`, selhání detailu se zachováním karty, prázdný výsledek při samých timeoutech scraperu a `UpstreamUnavailableError` bez výsledků při jiné chybě upstreamu. Ověř účinek na volajícího.
- Spusť `uv run pytest tests/test_ranking.py tests/test_provider_ranking.py` a související testy podle `run-tests`.
