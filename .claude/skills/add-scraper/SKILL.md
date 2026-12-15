---
name: add-scraper
description: "Přidat nový obchod, zdroj metadat nebo asynchronní scraper do provideru včetně registrace, offline testů a ověření vyhledávání."
---

# Přidání zdroje

1. Vyber stabilní klíč zdroje a nejbližší existující scraper. Od úvodní stránky ověř živě běžné vyhledání, platný neprázdný dotaz bez výsledků a detail. Prozkoumej veřejné API, HTTP GET, formulář, HTML a vložená data. Upřednostni stabilní JSON nebo serverové HTML, případný nutný POST řeš přes společný transport. Nedoplňuj selektory podle domněnek. Omezení zdokumentuj v README, poznatky do `memory/*.md`.
2. Ještě před kódem vytvoř čisté fixture, testy podle `test-parser` a `test-api` a ověř jejich selhání. Zahrň neúplná data, české znaky, formát audioknihy, falešnou shodu, identifikátory a případný fallback.
3. V `app/services/scrapers/` implementuj `BaseMetadataScraper`, `source_name` a async `search(query, author=None)` se sdíleným `HttpClient`. Selektory, URL a zdrojové převody drž uvnitř scraperu, HTML parsuj přes selectolax. Rozliš prázdná data a chybu upstreamu. Používej ověřené cílové domény a absolutní URL. Zajisti stabilní neprázdné `source_id`, jinak může deduplikace sloučit různé knihy.
4. Vrať `SourceBook` s doloženými hodnotami, trváním v minutách a explicitní sérií jen při jistotě. Nepřidávej detailové dotazy pro každou kartu. Pro chybějící údaje implementuj `enrich` pod limitem provideru a správně nastav `detail_loaded`. Zachovej společnou normalizaci a paralelní hledání.
5. Propoj stejný klíč v `app/main.py` (`build_all_scrapers`), `app/config.py` (`enable_zdroj` i `Settings.from_env`, zvaž výchozí UA), `.env.example` (`ENABLE_ZDROJ`) a `app/routers/search.py` (`provider_service_dependencies` → `provider_service_zdroj`). Otestuj volbu výchozího stavu a explicitní vypnutí ve všech testech, které sestavují seznam zdrojů. Samostatný endpoint zůstává dostupný i při vypnutí zdroje v globálním hledání.
6. Použij `update-openapi`. Doplň README, DEVELOPMENT, relevantní changelog a ukázku v `postman/collections/ABS metadata provider/`. Vyber stabilní kontrolu do `SEARCH_CHECKS` nebo zdůvodni výjimku. Spusť `run-tests`, ověř přes `live-smoke` zdrojovou cestu i agregaci. Uveď skutečný výsledek a případné omezení dostupnosti.
