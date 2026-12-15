---
name: release
description: "Připravit nebo vydat verzi provideru podle SemVer, aktualizovat changelog, tag a ověřit publikaci do GHCR."
---

# Vydání provideru

1. Rozliš návrh, přípravu souborů a skutečnou publikaci. Zkontroluj `git status --short --branch`, origin, cílovou větev a SHA, relevantní tagy a změny od posledního vydání na této větvi. Porovnej vzdálené reference, lokální stav, `pyproject.toml`, `uv.lock` a `CHANGELOG.md`. Nepřibaluj cizí rozpracovanou práci. Pokud už tag existuje, zjisti na jakém SHA a jak dopadl workflow. Tag nepřesouvej.
2. Respektuj zadanou verzi. Jinak zvol patch pro kompatibilní opravy, minor pro zpětně kompatibilní funkci, major pro porušení kompatibility. Zkontroluj případný rozpor s požadavkem. V `CHANGELOG.md` ponech `[Unreleased]` a pod něj vlož `## [vX.Y.Z] - YYYY-MM-DD` s datem vydání a anglickým shrnutím podle Keep a Changelog. Přesuň odpovídající položky bez duplikace.
3. Nastav `project.version` bez `v`. Spusť `uv lock` a `uv lock --check`. Zkontroluj změnu verze lokálního balíčku v locku a vysvětli případné další rozdíly. Ověř dokumentaci a změny kontraktu podle `update-openapi`. Verzi API a User-Agent neměň automaticky s verzí balíčku.
4. Ověř kandidáta podle `run-tests` a `security-scan` včetně obou skenů. Pro změny zdrojů přidej cílenou kontrolu `live-smoke`. Projdi nezávislé review. Při chybě nebo nedoložené povinné kontrole nevydávej. Při pouhé přípravě skonči přehledem změn a kontrol.
5. Při zadaném vydání použij `commit-style` a `Release vX.Y.Z`. Ověř obsah commitu, odešli schválenou větev na správný remote, zkontroluj zelené CI na tomto SHA a že vzdálená větev stále odpovídá. Před publikací znovu ověř volný tag, vytvoř `git tag vX.Y.Z SHA` a odešli jen `git push origin refs/tags/vX.Y.Z`. Žádné hromadné odeslání tagů ani force.
6. Ověř vzdálený tag a běh `.github/workflows/docker.yml` pro jeho SHA včetně Trivy a kroku Push image. Zkontroluj digest z push logu proti GHCR. Workflow dnes publikuje jen `ghcr.io/stecik/audiobookshelf_czech_metadata:latest`. Při selhání nebo pozdějším přepsání latest uveď přesný stav. Samostatnou GitHub Release vytvoř jen v zadaném rozsahu s poznámkami z changelogu. Nasazení vyžaduje samostatné zadání. Vrať verzi, SHA, odkaz na běh, digest a neověřené kroky.
