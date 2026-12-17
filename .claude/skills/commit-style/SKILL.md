---
name: commit-style
description: "Zvolit větev, navrhnout, zkontrolovat nebo vytvořit commity, uklidit lokální historii, synchronizovat větev přes rebase a odeslat změny na remote."
---

# Jednotné commity

Běžně pracuj přímo na `develop`. Větev `main` je pro stabilní vydání podle `release`. Pull request otevři jen na žádost nebo pokud ho vyžadují pravidla projektu. Před změnou větve ověř aktuální větev, upstream a pracovní strom. Při žádosti o návrh vrať jen zprávy a případné rozdělení.

## Jeden záměr na commit

Prohlédni `git status -sb`, `git diff --cached`, `git diff` a relevantní nové soubory. Oprava a regresní test patří k sobě. Připrav jen zamýšlené soubory nebo části změn. Zachovej cizí rozpracované i připravené změny.

- Piš anglicky ve tvaru `type(scope): imperative summary`. Vyžaduj jednu krátkou oblast malými písmeny, například `provider`, `api`, `monitor` nebo název zdroje. Začni konkrétním slovesem v rozkazovacím způsobu s malým počátečním písmenem. Bez tečky na konci. Cíl je 50 znaků, maximum 72 pro celý předmět.
- Použij `feat` pro funkci, `fix` pro opravu, `sec` pro bezpečnost, `refactor` pro úpravu bez změny chování. Další typy jsou `test`, `docs`, `ci`, `build`, `chore`, `perf`, `style` a `revert`. V těle po prázdném řádku vysvětli důvod, rizika a případnou migraci. U nekompatibilní změny přidej `!` před dvojtečku a patičku `BREAKING CHANGE: …`.
- Příklady jsou `fix(o2knihovna): deduplicate narrator credits`, `sec(api): redact tokens from logs` a `chore(release): prepare vX.Y.Z`.

Commit proveď jen na zadání. Zkontroluj přesný obsah, `git diff --cached --check` a příslušné testy. Při smíšeném indexu omez commit na ověřený obsah, nic cizího neodkládej. Ověř `git show --stat -1` a zbylý stav.

## Čistá historie a push

- Před synchronizací, přepisem nebo pushem ověř remote a cílovou větev. Po `git fetch <remote>` porovnej obě strany přes `git log --oneline --left-right <remote>/<větev>...HEAD`. Při prvním pushi ověř nepřítomnost větve přes `git ls-remote --exit-code <remote> refs/heads/<větev>` (kód 2) a porovnej historii s dohodnutou základnou.
- Pokud větev jen zaostává, použij fast-forward. Jinak preferuj rebase vlastních neodeslaných commitů na aktuální základ před merge commitem. Upravuj pouze vlastní prokazatelně neodeslané commity tohoto úkolu. Starší historii neměň. U sdílené nebo nejisté historie vytvoř nový commit.
- Opravu posledního commitu zapracuj přes `git commit --amend --no-edit`. Pro dřívější commit úkolu použij `git commit --fixup=<SHA>` a `git rebase -i --autosquash <základ>` od rodiče nejstaršího upravovaného commitu. Předem ověř celý přepisovaný rozsah. Poté zkontroluj historii, diff a zopakuj dotčené testy.
- Push proveď jen na zadání. Ověř celý odchozí rozsah včetně případných nesouvisejících commitů. Pokud uživatel neurčí jinak, dokonči všechny kontroly lokálně a odešli zamýšlené commity větve **jedním pushem** přes `git push <remote> HEAD:refs/heads/<větev>`, aby se zbytečně nespouštělo CI. Ověř výsledné vzdálené SHA. Vydání, tagy a nasazení vyžadují vlastní pověření.
- Při odmítnutí proveď fetch a znovu posuď stav. Respektuj ochranu větví. Nikdy nepoužívej samotné `--force`. Každý pokus o vynucený push vyžaduje předchozí výslovný souhlas uživatele pro konkrétní remote, větev, očekávané původní SHA a nové SHA. Teprve poté použij `git push --force-with-lease=refs/heads/<větev>:<očekávané-SHA> <remote> HEAD:refs/heads/<větev>`. Při selhání ověř nový stav a zastav se. Předchozí souhlas pro další pokus neplatí.
