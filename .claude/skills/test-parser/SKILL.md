---
name: test-parser
description: "Psát jednotkové a regresní testy parserů českých obchodů, fixture HTML či JSON, detailů a asynchronního fallbacku."
---

# Parser a transport

Vycházej z `tests/test_audioteka_parser.py` a příslušného `tests/test_ZDROJ_parser.py`. Testuj existující vstupní rozhraní scraperu.

1. Z doložené odpovědi vyber nejmenší věrnou část, zachovej kódování UTF-8, okolní strukturu, escapování a důležité atributy. Odstraň osobní údaje, cookies a tokeny. Krátký vzorek vlož přímo do testu, jinak do `tests/fixtures/`. Chybový formát přidej vedle původního.
2. Pro čistý parser vlož klienta odmítajícího síť. Ověř konkrétní `SourceBook` včetně stabilního ID, správného titulu s diakritikou, absolutních URL a relevantních polí. Odliš vypravěče od odznaků, nejednoznačné hodnoty nech prázdné. Přidej chybějící nebo zavádějící prvek a legitimně prázdnou odpověď.
3. Pro `search` a `enrich` použij `asyncio.run` a falešný async klient vracející fixture podle URL a parametrů. Eviduj volání, odmítni nečekané URL, ověř omezení detailů a zachování dat při chybě. U `_prefer_primary_results` mohou běžet oba požadavky současně. Ověř prioritu výsledku a chování při prázdném primárním výsledku, nespoléhej na pořadí dokončení.
4. Spusť `uv run pytest tests/test_ZDROJ_parser.py` a postupuj podle `run-tests`. Očekávání odvoď ze vzorku, nekopíruj aktuální výstup parseru jako etalon.
