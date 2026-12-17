---
name: commit-style
description: "Navrhnout, zkontrolovat nebo vytvořit commity, uklidit lokální historii, synchronizovat větev přes rebase a odeslat změny na remote."
---

# Jednotné commity

Prohlédni `git status --short`, `git diff --cached` a `git diff` včetně seznamu nových souborů. Odděl nesouvisející záměry, zachovej cizí rozpracované i připravené změny. Regrese a oprava patří k sobě.

- Piš anglicky ve tvaru `type(scope): imperative summary`. Malá písmena pro typ a oblast, stručné sloveso, bez tečky, předmět ideálně do 72 znaků. Oblast je stabilní název zdroje nebo části projektu jako `provider`, `api`, `monitor` či `skills`.
- `feat` přidává funkci, `fix` opravuje chování, `refactor` zachovává kontrakt. Pro samostatné změny použij `test`, `docs`, `ci`, `build` nebo `chore`. U nekompatibilní změny přidej `!` před dvojtečku a vysvětli migraci v `BREAKING CHANGE: …`.
- Příklad `fix(o2knihovna): deduplicate narrator credits`. Samostatný existující styl `Release vX.Y.Z` vyhraď přípravě konkrétního vydání. Tělo po prázdném řádku vysvětluje důvod a případné dopady.

Při žádosti o návrh vrať jen zprávy a případné rozdělení. Commit proveď pouze na zadání, po kontrole přesného obsahu a `git diff --cached --check`. Při smíšeném indexu omez commit na ověřený obsah, nic cizího neodkládej. Ověř `git show --stat -1` a zbylý stav.

## Čistá historie a push

- Před přepisem historie nebo pushem ověř remote a cílovou větev. Po `git fetch <remote>` porovnej existující větev přes `git log --oneline --left-right <remote>/<větev>...HEAD`. Při prvním pushi nové větve ověř její nepřítomnost přes `git ls-remote --exit-code <remote> refs/heads/<větev>` (kód 2) a pro porovnání použij ověřenou výchozí větev. Upravuj jen vlastní prokazatelně nepublikované commity daného úkolu. Opravu již sdíleného commitu ulož jako nový commit.
- Drobné opravy posledního lokálního commitu zapracuj přes `git commit --amend --no-edit`. Pro starší použij `git commit --fixup=<SHA>` a před odesláním `git rebase -i --autosquash <základ>` od rodiče nejstaršího upravovaného commitu. Zachovej samostatné logické změny a zkontroluj celý přepisovaný rozsah.
- Při synchronizaci preferuj rebase před merge commitem. Pokud se cílová větev posunula, přehraj vlastní nepublikované commity přes `git rebase <remote>/<větev>`. Když větev pouze zaostává, stačí fast-forward. Po přepisu zkontroluj historii, diff a zopakuj dotčené testy. Sdílenou historii bez výslovného zadání nepřepisuj a nepoužívej vynucený push.
- Push proveď jen na zadání. Pokud uživatel neurčí jinak, po dokončení kontrol odešli všechny zamýšlené commity větve **jedním pushem** přes `git push <remote> HEAD:refs/heads/<větev>`. Průběžné pushe po jednotlivých commitech zbytečně spouštějí CI. Předem ověř celý odchozí rozsah. Při odmítnutí kvůli posunu větve zopakuj fetch, porovnání a synchronizaci. Po každém úspěšném pushi porovnej vzdálené SHA s odeslaným commitem. Tag vydání řeší zvlášť `release` po úspěšném CI.
