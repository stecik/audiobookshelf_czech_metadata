---
name: fix-connector
description: "Opravit rozbitý konektor, nefunkční scraper, výpadek konkrétního obchodu nebo regresi ze Scheduled scrape monitor. Začni kontrolou GitHubu a smoke testu."
---

# Oprava konektoru

1. **GitHub a smoke.** Podle `live-smoke` najdi dotčený běh, SHA, selhávající krok a konkrétní kontrolu. Porovnej poslední úspěch a aktuální větev. Přečti report i když je běh zelený. Při nedostupnosti GitHubu zaznamenej omezení a pokračuj s dostupnými důkazy. Chyba instalace nebo buildu před smoke testem nedokládá chybu parseru.
2. **Lokální reprodukce.** Na lokálním kódu zopakuj stejný dotaz včetně autora proti cestě jednoho zdroje, srovnej časování, hlavičku `X-Upstream-Status` a očekávaný titul. Zkontroluj skutečný obsah odpovědi obchodu a postupně načtení, parser, filtr, detail a normalizaci. Při prázdném HTTP 200 zkontroluj i timeout scraperu v logu. Rozliš blokaci runneru, chybějící titul v katalogu a změnu formátu. Pokud zdroj lokálně funguje, hledej reprodukci v doložené odpovědi z CI. Bez důkazů o chybě neměň selektory ani očekávání testu.
3. **Regrese a oprava.** Použij `fix-bug` a `test-parser` nebo test odpovídající selhávající vrstvě. Ulož očištěný vzorek, prokaž selhání na starém kódu a oprav příčinu v odpovědné vrstvě. Ponech starý formát, pokud se stále používá. Nezakrývej chybu změnou na WARN, vyřazením zdroje či delším timeoutem.
4. **Ověření.** Spusť regresi, testy konektoru a `uv run pytest`. Restartuj lokální proces s novým kódem nebo znovu sestav dev image. Opakuj stejný smoke dotaz, zkontroluj metadata a podle rozsahu celý monitor. Uveď rozdíl před a po, odkaz na běh a zvlášť stav lokální kontroly a GitHubu. Bez nového běhu na opraveném SHA zůstává CI neověřené.
