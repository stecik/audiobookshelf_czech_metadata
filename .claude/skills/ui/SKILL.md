---
name: ui
description: "Navrhnout, implementovat nebo zkontrolovat změnu uživatelského rozhraní, webových komponent, stylů nebo Swagger UI. Vyžaduje modern-web-guidance a impeccable."
---

# Webové rozhraní

1. Pro webovou práci použij nejprve nainstalovaný `modern-web-guidance` na řešený vzor a `impeccable` podle jeho postupu pro návrh, implementaci či kritiku. Načti je z katalogu dostupných skillů. Pokud chybí, uveď omezení a neprohlašuj jejich kontrolu za provedenou.
2. Než přidáš komponentu, vyhledej stávající implementace, jejich varianty, použití, stavové styly a testy. Sdílej existující komponentu, doplň potřebnou variantu nebo vyčleň opakovaný vzor. Primární tlačítka mají jednu implementaci. Novou komponentu odůvodni rozdílem v chování či významu.
3. Vlastní barevné hodnoty i přepisy pro motivy drž v jediném `colors.css`. Nejprve najdi existující soubor a tokeny. Pokud chybí, při implementaci ho založ mezi zdroji stylů a ověř načtení i ve výsledném buildu. Pojmenovávej podle role, například `--color-action-primary`, `--color-on-primary`, `--color-focus-ring`, `--color-surface`, `--color-text-muted`. V komponentách používej `var(...)` včetně hover, focus, disabled a chybových stavů. Barevné literály a jména typu `--blue-500` do komponent nepatří.
4. Ověř sémantické HTML, klávesnici, viditelný fokus, kontrast, dlouhý český text, chybové stavy a úzký i široký viewport. Podle změny doplň test interakce a vizuální kontrolu v Chromu či integrovaném prohlížeči.
5. Zde se statické Swagger UI generuje z `app/openapi.py`. Při jeho změně zajisti přenos stylů do výstupu, funkčnost relativních cest na GitHub Pages a regeneraci podle `update-openapi`. Úprava parseru HTML obchodu sama o sobě není práce na UI.
