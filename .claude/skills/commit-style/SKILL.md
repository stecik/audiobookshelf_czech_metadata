---
name: commit-style
description: "Navrhnout nebo zkontrolovat zprávu commitu a rozdělení změn. Použij i před vyžádaným git commitem."
---

# Jednotné commity

Prohlédni `git status --short`, `git diff --cached` a `git diff` včetně seznamu nových souborů. Odděl nesouvisející záměry, zachovej cizí rozpracované i připravené změny. Regrese a oprava patří k sobě.

- Piš anglicky ve tvaru `type(scope): imperative summary`. Malá písmena pro typ a oblast, stručné sloveso, bez tečky, předmět ideálně do 72 znaků. Oblast je stabilní název zdroje nebo části projektu jako `provider`, `api`, `monitor` či `skills`.
- `feat` přidává funkci, `fix` opravuje chování, `refactor` zachovává kontrakt. Pro samostatné změny použij `test`, `docs`, `ci`, `build` nebo `chore`. U nekompatibilní změny přidej `!` před dvojtečku a vysvětli migraci v `BREAKING CHANGE: …`.
- Příklad `fix(o2knihovna): deduplicate narrator credits`. Samostatný existující styl `Release vX.Y.Z` vyhraď přípravě konkrétního vydání. Tělo po prázdném řádku vysvětluje důvod a případné dopady.

Při žádosti o návrh vrať jen zprávy a případné rozdělení. Commit proveď pouze na zadání, po kontrole přesného obsahu a `git diff --cached --check`. Při smíšeném indexu omez commit na ověřený obsah, nic cizího neodkládej. Ověř `git show --stat -1` a zbylý stav. Push, tag ani přepis historie z přípravy commitu nevyplývají.
