---
name: fix-bug
description: "Opravit chybu nebo regresi v aplikaci, konfiguraci či monitoru s prokazatelně selhávajícím testem před opravou."
---

# Regresní oprava

1. Reprodukuj vstup, očekávání a skutečný výsledek na stávajícím kódu. U rozbitého konektoru začni diagnostikou z `fix-connector`. Pokud už proběhla, použij její důkazy.
2. Najdi první vrstvu s chybným výstupem. Podle `run-tests` napiš minimální deterministický test veřejného chování. Přidej blízký případ, který má dál fungovat. Odděl upstream a systémový čas podle potřeby.
3. Spusť `uv run pytest cesta::test` před změnou implementace. Zkontroluj, že selhala zamýšlená podmínka. Při chybě importu oprav prostředí, při průchodu ověř vstup a reprodukci. Pokud reprodukci nelze doložit, popiš chybějící důkaz a vynech spekulativní opravu.
4. Oprav příčinu v nejmenším rozumném rozsahu. Ponech regresi v sadě a spusť stejný test, související testy a celou sadu. Zopakuj původní scénář. Vrať do hlavního workflow důkaz selhání před opravou, výsledek po ní a zbylá rizika.
