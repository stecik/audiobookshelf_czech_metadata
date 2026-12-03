# Audiolibrix series metadata

- The saved detail fixture `tests/fixtures/audiolibrix_book_detail.html` has `Série:` in `dl.alx-metadata`; its value is `Šikmý kostel #1` inside an anchor. The `1984` fixture has no series label.
- Parse only the explicit `Série:` definition-list value. A trailing numeric `#` suffix gives the sequence; otherwise preserve the complete series name without a sequence. Do not infer series from the book title, lead paragraph, or description.
- Store source values as `SourceBook.series_name` and `series_sequence` in both standalone detail parsing and detail enrichment. ABS requires `series` (not `name`) inside each series object.
- Keep language codes and subtitle handling as they were; the fork's unrelated changes are outside this feature.
