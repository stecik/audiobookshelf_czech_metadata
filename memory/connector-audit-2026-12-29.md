# Connector audit, 2026-12-29

All 17 connectors returned the same number of raw cards in both live passes
(183 total). Search requests fell from 23 to 20. Local parsing improved most
on Alza, Radiotéka, OneHotBook and Knihy Dobrovský. The network dominated
most searches. One live timing per source cannot establish a latency trend.

## Results

All times are in milliseconds. Each pair reads before → after. The **parser**
baseline is `6599df0`. The **live search** baseline includes the initial
async, Alza, Kanopa and Megaknihy repairs so all sources had working queries.
Cards are counted before ranking and filtering. The detail column measures
one top-ranked item. Luxor and the sampled Rozhlas API response need no
separate detail request.

| Connector | Cards | Search parser | Detail parser | Search HTTP calls | Live search | Main change |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| albatrosmedia | 1 | 0.347 → 0.317 | 1.078 → 0.967 | 1 → 1 | 296 → 312 | Lexbor |
| alza | 7 | 534.187 → 2.676 | 38.164 → 1.988 | 1 → 1 | 392 → 583 | Read product cards once, use mobile fallback |
| audiolibrix | 64 | 7.177 → 5.783 | 3.707 → 3.136 | 1 → 1 | 565 → 1279 | Lexbor, detect (EN) before stripping punctuation |
| audioteka | 8 | 0.272 → 0.271 | 1.151 → 1.050 | 1 → 1 | 226 → 203 | Decode Flight records, defer meta lookup |
| databazeknih | 20 | 0.975 → 0.874 | 0.423 → 0.384 | 1 → 1 | 421 → 200 | Lexbor |
| kanopa | 1 | 0.390 → 0.420 | 0.782 → 0.871 | 1 → 1 | 1081 → 3549 | New catalog, Lexbor |
| knihydobrovsky | 5 | 4.699 → 3.889 | 8.084 → 4.884 | 1 → 1 | 1262 → 1265 | Lexbor, decode raw JSON-LD |
| kosmas | 20 | 1.671 → 1.467 | 0.593 → 0.535 | 1 → 1 | 655 → 1633 | Lexbor |
| luxor | 13 | 0.524 → 0.519 | — | 2 → 1 | 1367 → 80 | Defer title-only retry until author miss |
| megaknihy | 2 | 2.015 → 1.717 | 2.189 → 1.851 | 1 → 1 | 1052 → 700 | Lexbor, raw JSON-LD, cover fallback |
| naposlech | 7 | 2.212 → 2.133 | 2.223 → 1.990 | 2 → 1 | 2334 → 3332 | Lexbor, public HTML first |
| o2knihovna | 19 | 0.916 → 0.754 | 0.686 → 0.625 | 1 → 1 | 125 → 453 | Lexbor |
| onehotbook | 1 | 1.180 → 0.748 | 1.165 → 0.983 | 1 → 1 | 307 → 258 | Lexbor, decode raw product JSON |
| palmknihy | 1 | 0.637 → 0.586 | 1.198 → 1.044 | 1 → 1 | 229 → 225 | Lexbor |
| progresguru | 1 | 0.039 → 0.039 | 0.181 → 0.182 | 2 → 1 | 239 → 182 | Send title only, rank by author locally |
| radioteka | 10 | 3.230 → 1.516 | 0.501 → 0.438 | 1 → 1 | 2744 → 2545 | Lexbor, check provider before reading attributes |
| rozhlas | 3 | 0.527 → 0.539 | — | 4 → 4 | 2474 → 126 | Keep parallel fallback and existing parsers |

## Interpretation

- Alza returned seven desktop cards in both parsers. The repair changed URLs,
  credits and descriptions. The additional Lexbor change on the repaired parser
  measured 2.494 → 2.356 ms for search and 2.190 → 1.882 ms for detail.
  Upstream access can still fail on both storefronts.
- Kanopa's old parser found **zero** matches on the new catalog and missed
  detail fields. The extra time buys a working result. Comparing the repaired
  adapter before and after Lexbor gave 0.442 → 0.401 ms for search and
  1.169 → 0.949 ms for detail.
- Audioteka's sampled description grew from 123 to 3,840 characters. Megaknihy
  recovered the cover URL. Apart from the four sources above, all replayed
  fields and ordering matched the original baseline. The additional Audiolibrix
  (EN) case is covered by a synthetic test.
- Luxor uses one request on an author hit. An empty response now costs two
  sequential round trips. Naposlech skips a REST request that returned 401.
  ProgresGuru returned no matches when the author was appended for three
  tested titles. Title-only searches found the expected books.
- Rozhlas still tries the editorial catalog before the API for each term.
  The catalog returned useful matches for other queries, including 1984.
  Dropping it would change result priority. The small differences in unchanged
  JSON parsers (Luxor, ProgresGuru and Rozhlas) are timing noise.
- All scrapers use async HTTP and offload synchronous parsers. The shared
  client also offloads text and JSON decoding from 64 KiB, avoiding an extra
  worker dispatch for small responses. Invalid JSON is an upstream failure.
  See [provider concurrency](provider-concurrency-2026-12-29.md) for a
  separate scheduling experiment.

## How to repeat the comparison

1. Use the locked environment with Python 3.12. Take the query and author
   from `scripts/smoke_live_checks.py` for each connector. For the separate
   Alza check use 1984 and George Orwell. Use a shared HTTP client with a
   20-second timeout. Count calls entering `HttpClient._request` during
   `scraper.search` only. Time that call once per version including I/O and
   parsing. Redirects inside HTTPX and enrichment are excluded from the count.
2. Keep the successful parser input per source in memory. Rank and filter
   cards with the provider and collect the first matching detail input and
   its partial book. Replay the same HTML or decoded JSON and partial book
   through both parser versions. Compare complete SourceBook values in order.
   For Rozhlas time only the successful API response. For Naposlech replay
   the public page. Raw live responses are deliberately omitted from Git.
3. In the same process, alternate which parser runs first. Discard two warm-up
   pairs, then take the median of 51 paired calls using `perf_counter_ns`
   (seven pairs for the original Alza parser). Exclude I/O, HTTP decoding,
   thread dispatch, ranking and serialization. Each source has one sample,
   so small changes and absolute times can vary across runs and machines.
