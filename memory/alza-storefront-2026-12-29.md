# Alza search and details

- Both desktop and mobile returned seven audiobook cards for 1984 George Orwell.
  Availability varies. The same product detail returned desktop 403 and mobile
  200. If both hosts refuse access, keep reporting an upstream error.
- Read desktop `.fb` and mobile `.js-box.item` containers once. Mobile title
  text lives in `.item__name`. Its parent includes price and rating. The
  `.phase-not-found-info` element means a legitimate empty desktop search.
- The mobile detail repeats Podrobnosti and Kategorie in navigation. Use
  explicit parameter attributes for genres and duration, keeping the first
  precise duration over the rounded one. Search snippets can truncate credits.
- Search results are not a dedicated CI check. The site disallows crawling
  `/search.htm` in robots.txt. Avoid scheduled bulk collection.
- Median local parse time over three runs on the same 1984 search response
  went from 570 to 3 ms on desktop and 514 to 2 ms on mobile. Both parsers
  returned the same seven product IDs. Mobile snippets omit some authors,
  so the provider can retain fewer matches after author filtering.
