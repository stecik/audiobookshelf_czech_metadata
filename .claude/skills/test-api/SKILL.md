---
name: test-api
description: "Psát offline integrační a kontraktní testy FastAPI pro /health, /search, zdrojové endpointy, autentizaci, konfiguraci a OpenAPI."
---

# Testy rozhraní ABS

Použij vzor `tests/test_search_api.py`. Proměnné nastav přes `monkeypatch` před `create_app()`. Pro každý test vytvoř vlastní aplikaci a `with TestClient(app) as client:` kvůli lifespan. Podvrhni async službu přes `app.dependency_overrides`, pro globální cestu klíčem `get_provider_service`, pro zdroj klíčem `provider_service_dependencies["zdroj"]`. Při zamítnutí požadavku ověř, že se vyhledávání nezavolalo.

- Testuj relevantní kombinace `/health` bez tokenu, povinné `query`, trimování, volitelného autora, prázdných výsledků a `matches` s přesnými názvy polí ABS, minutami a vynecháním `None`. Ověř i argumenty stubu.
- Při nastaveném tokenu zkus chybějící a chybnou hlavičku (401) i platný prostý token a Bearer. Rozliš validační 422 při chybějícím dotazu od explicitní chyby pro bílé znaky.
- Pro `UpstreamUnavailableError` ověř 502 a JSON. `X-Upstream-Status` je jen na zdrojové cestě při známém kódu. Porovnej stejnou chybu globálně.
- V `tests/test_source_configuration.py` ověř výchozí stav a přepnutí `ENABLE_*`. Vypnutí pro globální hledání zachovává samostatnou trasu. Ověř ji i proti skutečnému registru aplikace bez přístupu k síti, aby override nezakryl chybějící registraci.
- Spusť `uv run pytest tests/test_search_api.py tests/test_source_configuration.py tests/test_openapi_docs.py`. Změny schématu promítni podle `update-openapi`.
