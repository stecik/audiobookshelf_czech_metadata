---
name: live-smoke
description: "Spustit živý smoke test lokálního provideru nebo vyhodnotit výsledky a varování GitHub Actions pro scrape-monitor.yml."
---

# Živá kontrola vyhledávání

Čti i průběh opakování. Pokud po neúspěšné obsahové kontrole přijde blokace runneru, `run_with_retries` zachová původní FAIL a připojí zprávu o blokaci. Samotná poslední HTTP odpověď by vedla ke špatné diagnóze.

- Ověř origin. Na GitHubu čti Actions → Scheduled scrape monitor, případně `gh run list --workflow scrape-monitor.yml --limit 10` a `gh run view RUN_ID --log --job JOB_ID` (ID jobu zjisti z detailu běhu). Projdi `Show smoke report` nebo artefakt `scrape-monitor-report` se `smoke-report.md` a `docker-logs.txt`. Zaznamenej odkaz, SHA, první chybný krok, cestu, stav, pokusy, vzorky titulů a délku. Náhradní report při selhání přípravy nemusí obsahovat kontroly. Rediguj citlivá data.
- Porovnej `.github/workflows/scrape-monitor.yml` a `SEARCH_CHECKS` v `scripts/smoke_live_checks.py` na příslušné revizi. `soft_fail` má jeden pokus a případný WARN. S `--warn-on-runner-blocks` je u označených kontrol 502 s `X-Upstream-Status` 403/429 varování. Prázdné výsledky nebo špatný titul se tím neomlouvají. Ne každý zdroj má samostatnou kontrolu.
- Pro reprodukci nastav v prostředí samostatného procesu `REQUEST_TIMEOUT_SECONDS` i `SCRAPER_TIMEOUT_SECONDS` podle CI (aktuálně 20) a spusť na volném portu `uv run uvicorn app.main:app --host 127.0.0.1 --port 8000`. Při zapnuté autentizaci zajisti klientovi shodný `AUDIOBOOKSHELF_AUTH_TOKEN` bez výpisu.
- Pro běh v Dockeru nejprve ověř obě výsledné hodnoty u služby `provider` v `docker-compose.dev.yml`. Z výstupu `docker compose -f docker-compose.dev.yml config --format json` zobraz jen oba timeouty. `SCRAPER_TIMEOUT_SECONDS` se bere z `env_file`, samotné nastavení v shellu nestačí. Pokud hodnoty nesedí, použij Uvicorn beze změny `.env`. Při shodě můžeš použít `docker compose -p abs-smoke -f docker-compose.dev.yml up -d --build provider` s volným názvem projektu a portem.
- Ověř `/health`. Pro jediný zdroj pošli GET na `/{zdroj}/search` s URL kódovanými `query` a případným `author`. Ověř HTTP 200, neprázdné `matches` a výskyt očekávaného titulu podle normalizace skriptu. Úspěch globálního vyhledání může pocházet odjinud.
- Celý monitor kontaktuje reálné weby. V rámci zadané živé kontroly spusť `uv run python scripts/smoke_live_checks.py --base-url http://127.0.0.1:8000 --report-file CESTA` s volnou dočasnou cestou mimo repo. Přidej `--warn-on-runner-blocks` pro shodu s CI. Projdi PASS, WARN i FAIL, samotný exit code nestačí. Ukonči pouze vlastní instanci. Testy monitoru samotného běží offline v `tests/test_smoke_live_checks.py`.
