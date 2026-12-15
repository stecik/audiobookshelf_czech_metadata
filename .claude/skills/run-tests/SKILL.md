---
name: run-tests
description: "Vybrat, spustit a vyhodnotit offline testy pytest pro změny provideru, testovací sady nebo CI."
---

# Volba testů

Použij `uv sync --locked` při přípravě prostředí a `uv run pytest` z kořene repozitáře. Před implementací nejprve spusť nový test přes `uv run pytest cesta::test` a ověř důvod selhání. Poté zopakuj test, příslušnou skupinu a celou sadu.

| Změna | Skill nebo cílený test |
| --- | --- |
| HTML, JSON, detail a fallback zdroje | `test-parser` |
| Řazení, normalizace, deduplikace a souběh | `test-provider` |
| HTTP, autentizace, konfigurace, schéma | `test-api` |
| Retry a vyhodnocení monitoru | `uv run pytest tests/test_smoke_live_checks.py` s podvrženými odpověďmi a nulovou prodlevou |

U změn napříč vrstvami kombinuj testy. Pytest nesmí potřebovat živý obchod, přístupové údaje ani běžící službu. `live-smoke` slouží pro samostatnou živou kontrolu. Celé sady nespouštěj současně v jednom checkoutu, generátor dokumentace má sdílený testovací adresář.

Uveď přesný příkaz, počet úspěchů, selhání, přeskočení a první relevantní chybu. Rozliš selhání sestavení prostředí a selhání aserce. Nevybrané testy ani přerušený běh nepočítej jako úspěch.
