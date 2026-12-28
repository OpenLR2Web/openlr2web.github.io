# Metadata refresh checkpoint

Repository: `OpenLR2Web/openlr2web.github.io`

Candidate source commit: `b3888ae1f1649faae6ebe3d5aa0d77cc9bfd7413` (parent `d6a4007a76fc37fa325bd05030a4990cf39b56e3`). The candidate remains on `candidate/site-metadata-refresh`; main was read-only checked at the parent commit.

## Targeted archive check

Ran `python3 scripts/sync_tables.py --only criyajuh table-51 obj-seojoon`. This refresh reads standard table header/data metadata only and never follows row links. All three attempts stopped before HTTP because DNS resolution failed in this environment (`Temporary failure in name resolution`). No metadata body was obtained, so the three entries remain unavailable/unverified and no data or source dates were inferred.

The supplied capture references are:

- `criyajuh`: `0b83bfd593c327e065d9ca482824cf838aafc2c0` header; Wayback replay candidate in catalog.
- `table-51`: `f55fa460cbb31078779d33185e7ff741e5208fff` header; Wayback replay candidate in catalog.
- `obj-seojoon`: `03882d74afef024516d89407bd6253f4794cceb5` header; Wayback replay candidate in catalog.

## One-time K-SPIN snapshot

The user clarified that K-SPIN was authorized as a one-time capture from its current raw GitHub source. Its 170 rows were retrieved on 2026-12-28 and verified byte-for-byte against immutable source commit `2c7f52a19d5495689ee951d60644e33922c45daf`. Header/data Git blob IDs are `cea8a1e332c469cf3e9ff5fa64863b4f1c63920e` and `11c9dded253fd9eef0468905c750e03d9503bd5f`; data/header SHA-256 values are `f9e5cf3fc512b7eee4655981fb88eae14475fa4c596517273b9c0c55a2b04834` and `23c194b8224a538f19b734de0ccda9e6d007bc061eb3e81c72c63241ade8fb0a`. The catalog records the exact retrieval timestamp and pinned commit URLs. This is a current one-time capture, not a historical Wayback claim.

The 38 previously successful archives retain their local headers, source headers, and JSON data files byte-for-byte. Two generated presentation entry pages (Normal 1 and Insane 1) update display labels only.

## Verification

`python3 -m unittest discover -s scripts -p 'test_*.py'` passed (11 tests). This validates code behavior with synthetic fixtures, not access to the historical archive bodies. Do not deploy the three pending sources as available until metadata-only retrieval can verify matching archived headers and data.

## GitHub Actions publication (2026-12-28)

Dispatched full refresh run `52317723781` from source head `3e190e50185d37922efc896762a4287a55ebc881`. Updater tests passed (11 tests); the runner processed 415 eligible sources: 378 available, 30 unavailable, 6 restricted, and 1 link-only. The updater committed catalog/snapshot changes as `2c43c565c22aed0f27d83c2f3cdea2e836729708`. The Pages deployment job succeeded and GitHub Pages deployment status is `success` at `https://openlr2web.github.io/`. The overall workflow is marked failed only because its `report-fetch-failures` job deliberately exits nonzero when source fetches fail.

Corrected one-time source results in that run:

| ID | Result |
| --- | --- |
| `k-spin` | Available; 170 rows from the pinned current source commit listed above |
| `criyajuh` | Unavailable; HTTP 404 from replay |
| `eringi` | Unavailable; HTTP 404 from replay |
| `obj-seojoon` | Unavailable; HTTP 404 from replay |
| `overjoy-3` | Unavailable; replay timed out after 3 attempts |
| `starfox` | Unavailable; replay timed out after 3 attempts |
| `table-83` | Unavailable; replay timed out after 3 attempts |
| `table-51` | Unavailable; replay timed out after 3 attempts |
| `table-65` | Unavailable; replay returned `text/html` where JSON was expected |
| `table-7` | Unavailable; replay returned `text/html` where JSON was expected |
| `pt` | Unavailable; CSV exceeded the 16 MB metadata limit |
| `pms-5` | Unavailable; replay timed out after 3 attempts |
| `pastoral-upper` | Available; new PASTORAL(UPPER) metadata snapshot |

The 38 previously successful archive tables still have identical local header, source-header, and JSON-data files (114 files compared with the preceding main commit). Two generated entry pages update display labels only. Direct shell/browser access to the public HTTPS page was blocked in this Cloud session (network CONNECT 403 / browser requirements unavailable), so the live response body was not independently fetched here; deployment status and workflow artifact succeeded.
