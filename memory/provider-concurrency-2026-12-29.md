# Provider concurrency, 2026-12-29

- Rozhlas uses parallel fallback requests. On cancellation, stop and await the
  fallback even when the primary has not returned yet. Luxor retries an empty
  response sequentially and ProgresGuru sends only the title.
- All 17 adapters already used async HTTP. Run synchronous parsers in workers.
  Keep the original ranking cutoff and avoid scheduling duplicate details.
  Audioteka can reuse its parsed detail ID or reference ID on fallback.
- Local diagnostic on Python 3.12, four concurrent searches for 1984 / George
  Orwell, 11 in-memory HTML search fixtures, details off, six batches per run.
  The median longest gap between event loop turns (sleep(0) probe) went from
  82 ms to 16–20 ms. Batch time went from 100 ms to 88–91 ms. This measures
  scheduling under simultaneous responses, not network latency.
