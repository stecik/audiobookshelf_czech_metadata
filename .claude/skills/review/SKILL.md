---
name: review
description: "Provést nezávislé code review nebo kontrolu změn z hlediska správnosti, složitosti, počtu dotazů, bezpečnosti, UI a testů."
---

# Nezávislé review

Pracuj jako samostatný hodnotitel jen pro čtení. Dalšího hodnotitele nevytvářej. Porovnej zadání a kritéria se skutečnými změnami, včetně staged, unstaged a relevantních nových souborů. U větve ověř správnou základnu. Zkontroluj volající, testy a okolní kód.

- **Správnost.** Projdi běžný, prázdný, hraniční a chybový vstup až po odpověď. Kontroluj kontrakt ABS, zachování dat a identifikátorů, konfiguraci zdrojů, souběh, timeouty, rušení úloh a částečná selhání. Vyžádej konkrétní test pro nechráněnou regresi.
- **Složitost.** Vyčísli počet HTTP požadavků nebo databázových dotazů při N výsledcích a více zdrojích. Započti paralelní fallback, retry, duplicity a detailové volání před i po filtrování. Hledej N+1, zbytečné čekání, opakované parsování a neomezené dávky. Uveď pozorovatelný dopad a možnost měření.
- **Bezpečnost.** Zkontroluj autorizaci všech variant tras, zacházení s nedůvěryhodnými URL a přesměrováním, validaci dat, výstup HTML, citlivé logy, oprávnění CI a závislosti. Ověř případné výsledky `security-scan`. Zkontroluj oddělení publikovaného image od vývojového Compose.
- **UI.** Při změnách rozhraní použij `ui`. Prověř stávající komponenty, varianty a stavy, jediný `colors.css`, sémantické tokeny, kontrast, fokus, klávesnici a mobil. Odhal paralelní implementace téže primární akce.
- U dokumentů a skillů projdi odkazy, příkazy, skutečné scénáře, výběr skillu a kolize pravidel. U každé oblasti hodnotíš jen to, čeho se změna týká.

Vrať potvrzené nálezy podle závažnosti s cestou a řádkem, podmínkou, dopadem, doporučením a způsobem ověření. Odděl otázky a dřívější vady mimo změnu. Pokud nic nenajdeš, řekni to a uveď meze provedené kontroly.
