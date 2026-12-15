---
name: update-openapi
description: "Aktualizovat kontrakt FastAPI, statické OpenAPI pro GitHub Pages a příklady požadavků pro ABS."
---

# Aktualizace dokumentace API

Stávající test zapisuje do dočasného adresáře. Odchylku publikovaného souboru ověř samostatně z kořene projektu.

```sh
uv run python -c "import json, pathlib; from app.main import create_app; assert json.loads(pathlib.Path('docs/openapi.json').read_text(encoding='utf-8')) == create_app().openapi()"
```

- Porovnej upravovanou trasu v `app/routers/search.py`, registraci v `app/main.py`, typy v `app/models.py`, normalizátor a `app/openapi.py`. Pro zdroj přidej příslušnou položku `OPENAPI_TAGS`. U změn veřejného chování nejprve přidej `test-api` včetně ověření schématu v `tests/test_openapi_docs.py`.
- Ověř vygenerované cesty, tagy, query parametry, schéma `AuthorizationHeader`, stavy a příklad odpovědi oproti skutečnému JSON. Zkontroluj volitelná pole ABS a kompatibilitu současných klientů.
- Spusť `uv run python scripts/build_openapi.py` z kořene. Projdi `git diff -- docs/openapi.json docs/index.html docs/.nojekyll`. Zdroj Swagger UI je v `app/openapi.py`. Ruční opravy výstupu by další generování přepsalo. Při změně vzhledu použij `ui`.
- Aktualizuj odpovídající příklady v README, DEVELOPMENT a `postman/collections/ABS metadata provider/` bez reálných tokenů. Spusť `uv run pytest tests/test_openapi_docs.py tests/test_search_api.py`. Potvrď shodu `docs/openapi.json` s `create_app().openapi()` a odkaz `./openapi.json` ve statickém HTML. Nepřepisuj jiné kolekce a nemaž obsah `docs/`.
