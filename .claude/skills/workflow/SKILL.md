---
name: workflow
description: "Řídit projektovou změnu od specifikace a plánu přes testy a implementaci až po nezávislé review, ověření a úklid."
---

# Pracovní postup

Hlavní agent vede jeden cyklus pro celou změnu. Dílčí skilly a delegované úkoly vracejí výsledek do něj. Samostatná analýza, návrh nebo review bez změn zůstávají v zadaném rozsahu.

1. Načti `CLAUDE.md`, potřebné projektové skilly a relevantní poznámky z `memory/`. Zkontroluj výchozí stav souborů. Zvol jedinečný název úkolu a eviduj vlastní soubory.
2. Vytvoř `docs/specs/nazev.md` s cílem, hranicemi, očekávaným chováním, chybovými stavy a ověřitelnými kritérii přijetí.
3. Vytvoř `docs/plans/nazev.md` s pořadím kroků, předpokládanými místy změn, testy, ověřením a riziky. Nepřepisuj existující dokumenty.
4. Projdi kód od vstupu po výstup včetně testů a souvisejících konfigurací. Oprav chybné předpoklady v obou dokumentech. Při opravě konektoru začni postupem `fix-connector`.
5. Napiš testy a ověř, že zachytí chybějící chování. U opravy vždy nejdřív prokaž regresi. Pro dokumentaci a skilly připrav konkrétní kontrolu či scénář podle `write-skill`.
6. Implementuj změnu podle plánu. Uprav související dokumentaci. Trvalá zjištění patří do `memory/` jako Markdown.
7. Spusť cílené kontroly a související sadu podle `run-tests`, u skillů proveď jejich scénáře. Při selhání se vrať k příčině a zopakuj kroky 5–7.
8. Vytvoř nezávislého subagenta bez historie pro `review`. Dej mu zadání, kritéria, rozsah změn včetně nových souborů a přístup ke skutečnému diffu. Vyžádej kontrolu pouze pro čtení, nikoli další delegování. Pokud delegace není k dispozici, přiznej neprovedenou kontrolu.
9. Ověř nálezy. Pro potvrzenou vadu doplň regresi a vrať se k bodu 6 včetně testů a nového nezávislého review. Po čistém review pokračuj bodem 10.
10. Při viditelné nebo interaktivní změně podle potřeby ověř výsledek v Chromu či integrovaném prohlížeči. Nová chyba znovu otevírá cyklus opravy, testů a review.
11. Do chatu stručně uveď změnu, výsledky kontrol, zbývající chyby a neověřené kroky.
12. Jen při splnění kritérií a dokončení kontrol smaž výhradně vlastní specifikaci a plán tohoto úkolu podle přesných cest. Ověř stav pracovního stromu. Při blokaci ponech pracovní dokumenty s otevřenými kroky. Zachovej ostatní plány i veřejné soubory v `docs/`.
