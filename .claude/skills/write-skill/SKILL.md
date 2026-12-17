---
name: write-skill
description: "Napsat, upravit nebo prakticky ověřit projektový skill pro Claude a Codex. Použij při tvorbě SKILL.md a ladění jeho spouštění."
---

# Psaní skillu

Vyber reálné zadání a hraniční případ. Předem stanov pozorovatelná kritéria úspěchu včetně toho, co má zůstat beze změny. Zkontroluj překryv se stávajícími skilly a ověř pokyny podle zdrojů v projektu.

1. Napiš skill do `.claude/skills/nazev/SKILL.md`. `.agents/skills` je odkaz. Použij YAML s `name` shodným s adresářem (malá písmena ASCII, číslice a spojovníky) a výstižným `description` s podmínkami použití. Popiš rozhodnutí, zdroje, ověření výsledku a meze oprávnění. Do tabulky v `CLAUDE.md` vlož právě jeden odkaz na `./.claude/skills/nazev/SKILL.md` s názvem skillu jako textem. `AGENTS.md` ponech jen jako odkaz na `CLAUDE.md`. Z kořene ověř YAML, odkazy a obě cesty pomocí `uv run --no-project --with pyyaml python .claude/skills/write-skill/scripts/test_skills.py`.
2. Vytvoř nového subagenta bez historie. Dej mu cestu ke skillu, zadání, nutné vstupy, povolené operace a požadovaný výstup. Neprozrazuj řešení ani předchozí nálezy. Vyžádej skutečný výsledek práce, třeba návrh patche, měření nebo vyhodnocení vzorku. Použij izolované prostředí nebo práci jen pro čtení.
3. Porovnej výstup s kritérii. Ověř artefakty, chování v hraničním případě i vedlejší účinky. Rozliš nedostatek instrukcí od chyby prostředí.
4. Odstraň příčinu každého zjištěného nedostatku ve skillu a obnov strukturální kontrolu.
5. Po každé úpravě opakuj od bodu 2 s čerstvým subagentem. Skonči po průchodu bez zbývajících nedostatků. Při blokaci uveď neověřené kroky, důvod a poslední výsledek. Nikdy nezaměňuj vlastní kontrolu za nezávislý pokus.

Při testu samotného `write-skill` nech autora vytvořit jiný, koncový skill a vyzkoušet jej dalším subagentem. Tester koncového skillu jen vykonává zadaný úkol. Nespouští další cyklus psaní skillů. Stručně zaznamenej scénář, výsledek a opravy.
