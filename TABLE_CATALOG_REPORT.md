# OpenLR2 Web table catalog implementation report

## Scope and source

Based on published design commit `955cbe47bc9661b16004bb4d3625d83d314df432` in `OpenLR2Web/openlr2web.github.io`. The existing homepage, `/tables/`, `/game/`, styles, and design structure are retained; the fictional table rows and demo copy have been replaced.

The catalog was populated from the public DARKSABUN table listing at <https://darksabun.club/table/tablelist.html> and the registry endpoint advertised by that page at <https://script.google.com/macros/s/AKfycbzaQbcI9UZDcDlSHHl2NHilhmePrNrwxRdOFkmIXsfnbfksKKmAB3V65WZ8jPWU-7E/exec?table=tablelist>. The listing contained 457 entries: SP 319, DP 49, PMS 23, EVENT 57, and etc 9. All entries retain source display name, category, classification, symbol, comment, source date, and canonical source URL. All 457 canonical source URLs are present and use HTTP or HTTPS. Stable IDs are unique.

Preservation classification follows source metadata: 36 rows have the exact comment `Converted by Ribbit`; 4 names contain `EXOPLANET`; these 40 are archives. The other 417 entries are marked for weekly mirroring. No names or modes were inferred from chart payloads.

## Redistribution and endpoint status

The listing provides no redistribution terms for the linked table header/data payloads. In line with the task’s source restriction, I did not fetch or copy those payloads. Every row is `link-only`, has `redistribution: unverified`, keeps the original source URL, and has null `updatedAt`, `lastAttemptAt`, and `lastSuccessAt`; its visible action opens the original source. Therefore local per-table `/tables/<stable-id>/header.json` and `data.json` paths do not exist yet (verified as 404 for a representative archive). No chart files, BMS archives, audio, keysounds, video, credentials, or game assets were fetched.

The updater is ready to handle sources after their terms and exact JSON endpoints have been verified and explicitly recorded in the catalog. It will only mirror rows marked approved with declared HTTPS header/data JSON URLs; its behavior is covered by synthetic fixtures. A weekly workflow is configured for Monday 03:00 UTC and manual dispatch, but it does not fetch any current entry because no source is approved. This is the remaining blocker to locally playable table endpoints and successful initial snapshots.

## Verification

- Four synthetic updater unit tests passed, including URL/redirect constraints, data-reference validation, successful mirror writes, immutable archive behavior, and preservation of last-good mirror state on a later error.
- Python compilation and `git diff --check` passed.
- Local HTTP returned 200 for `/tables/`, `/tables/catalog.json`, `/assets/tables.js`, and `/assets/site.css`.
- Headless Chromium loaded 457 entries without page errors. Search returned 4 EXOPLANET entries; archive filter returned 40; category filter returned 49 DP entries; reset restored all 457.
- At 360 px viewport width, the page had no horizontal overflow.
- Stable ID, mode-count, source URL scheme, and category-count checks passed.

The local HTTP check confirmed the expected absence of a representative per-table JSON endpoint while redistribution is unverified. No public-site data endpoint can be claimed or tested until permission and a verified source endpoint are available.
