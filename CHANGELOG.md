# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [v1.1.2] - 2026-12-29

### Fixed

- Restored Kanopa search and detail metadata after the store migration.
- Fixed Alza audiobook cards and credits, with a mobile storefront fallback when desktop requests are blocked.
- Restored full Audioteka descriptions, Megaknihy covers and Audiolibrix English language hints.
- Isolated malformed JSON responses so a single source cannot discard results from other providers.
- Corrected the published OpenAPI schema to show the existing `series` field for series names.

### Changed

- Moved parsing off the event loop across all 17 connectors and reduced duplicate detail requests.
- Reduced redundant searches on Luxor, Naposlech and ProgresGuru.

## [v1.1.1] - 2026-12-14

### Fixed

- Restored O2 Knihovna search for current audiobook URLs and removed duplicate narrator credits.
- The scheduled monitor distinguishes Kanopa and OneHotBook HTTP 403/429 responses from missing or incorrect search results.

### Changed

- Reduced default retry waits per failing live check from 75 minutes to 30 seconds in total.

## [v1.1.0] - 2026-12-03

### Added

- Audiolibrix series metadata from explicit book detail labels, including optional sequence, in the Audiobookshelf response.

## [v1.0.6] - 2026-12-03

### Added

- Trivy scans of locked dependencies and the runtime image in CI, with a scan gate before publishing tagged images.

### Security

- Updated FastAPI, Starlette, AnyIO, certifi, idna, pytest, and Pygments to patched versions; switched the runtime image to Alpine and removed build-only Python tooling from it.

## [v1.0.5] - 2026-09-24

### Fixed

- Megaknihy: updated search markup parsing, analytics payload fallback, browser-like request headers and retry without diacritics
- ProgresGuru: switch to the new `api.progresguru.cz/api/v1` JSON API (old `progresguru.cz/api/audiobooks` returns 404)
- Smoke checks: Audiolibrix and Megaknihy are soft checks (single attempt, reported as WARN, non-blocking) because GitHub-hosted runner IPs get rejected upstream
- Smoke checks: send `AUTHORIZATION` header when `AUDIOBOOKSHELF_AUTH_TOKEN` is set

## [v1.0.4] - 2026-05-28

### Fixed

- Naposlech

## [v1.0.3] - 2026-05-01

### Fixed

- Rozhlas

## [v1.0.2] - 2026-03-19

### Added

- OpenAPI docs
- databazeknih endpoint
- monitoring action

### Fixed

- alza endpoint

### Changed

- ENABLE_ variables now only affect the global search

## [v1.0.1] - 2026-03-16

### Added

- Added `SCRAPER_TIMEOUT_SECONDS` environment configuration with a default of 8 seconds.
- Added provider-level timeout tests covering partial timeout and all-scrapers-time-out behavior.
- Postman collections.

### Changed

- Limited each scraper search and detail-enrichment task to a single configurable time budget so slow sources no longer block faster ones.
- Updated the runtime documentation in `README.md`, `DEVELOPMENT.md`, and `.env.example` to describe the scraper timeout behavior.

## [v1.0.0] - 2026-03-16

### Added

- Added source-specific provider endpoints alongside the global Audiobookshelf-compatible `/search` endpoint.
- Added support for additional Czech audiobook sources including OneHotBook, Albatros Media, Kosmas, Palmknihy, and ProgresGuru.
- Added parallel scraping execution to reduce end-to-end search latency.
- Added Docker build automation
