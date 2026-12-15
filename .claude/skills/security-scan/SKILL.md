---
name: security-scan
description: "Provést kontrolu zranitelností závislostí a Docker image pomocí Trivy, vyhodnotit security CI nebo ověřit opravu nálezu."
---

# Trivy a bezpečnostní aktualizace

Řiď se aktuálními `.github/workflows/security.yml` a `docker.yml` ve stejné složce. Ověř revizi, verzi Trivy, čerstvost databáze a oba reporty. Lze použít artefakty CI pro tentýž obsah. Lokálně z kořene použij jedinečnou značku image a nové cesty pro reporty mimo repo místo ukázkových názvů.

```sh
uv lock --check
trivy fs --scanners vuln --include-dev-deps --skip-dirs .git,.venv,security-report --timeout 10m --format json --output deps.json .
docker build --pull -t abs-provider:local-scan .
trivy image --scanners vuln --timeout 10m --format json --output image.json abs-provider:local-scan
```

- Ověř úspěch každého příkazu. Výchozí exit code skeneru může být nula i při nálezu. Ověř v obou JSON neprázdné pole `Results`, v prvním cíl `uv.lock` a v druhém správný runtime image, OS a balíčky Pythonu. Neplatný, chybějící či neúplný sken není čistý výsledek.
- Pro každý report sečti `Results[].Vulnerabilities[]` podle `Severity` včetně položek bez `FixedVersion`. Jakýkoli HIGH nebo CRITICAL blokuje vydání. Uveď cíl, balíček, nainstalovanou verzi, ID, závažnost a dostupnou opravu. Nepoužívej `--ignore-unfixed` ani výjimky pro dosažení zeleného výsledku.
- Při zadané opravě rozliš závislost projektu, vývojový nástroj a systémový balíček. Ověř původ přes `uv tree --invert --package NAZEV` nebo vrstvy Dockerfile. Aktualizuj cíleně přes uv, případně základní image. Zkontroluj diff, `uv run pytest` a oba nové skeny včetně čerstvého buildu. Při pouhé kontrole neměň závislosti ani nepublikuj image.
