# OpenLR2 Web

Static site for `https://openlr2web.github.io/`. The published routes are `/`, `/tables/`, and `/game/`; the table catalog is `/tables/catalog.json`.

## Table catalog

`tables/catalog.json` mirrors the public listing metadata from [DARKSABUN Table List](https://darksabun.club/table/tablelist.html) and its public JSON registry endpoint. It currently contains all 457 listed entries (SP, DP, PMS, EVENT, and etc), with exact display names, categories, classifications, symbols, comments, source dates, and canonical source URLs. Each entry has a stable ID.

`mode` is the intended preservation policy: `archive` for the four names containing EXOPLANET and the 36 entries whose source comment is exactly “Converted by Ribbit”; `mirror` for the other entries. This classification is based on the source listing metadata. All rows currently have `status: "link-only"`, `redistribution: "unverified"`, and link to their original source. The listing does not state redistribution terms for its linked table payloads. Until those terms are verified per source, no header or data JSON is copied. Consequently there are no local per-table `/tables/<id>/header.json` or `data.json` endpoints yet.

Catalog fields preserve the source listing without inventing timestamps: `updatedAt`, `lastAttemptAt`, and `lastSuccessAt` are null until a fetch is actually attempted or succeeds. `useUrl` points to the original source for link-only rows. `headerUrl` and `dataUrl` must be explicitly populated from verified standard endpoints after redistribution is approved; the sync script will not guess them from landing pages.

## Metadata updater

`.github/workflows/table-metadata.yml` schedules Mondays at 03:00 UTC and supports manual dispatch. It uses the repository token with `contents: write`, a concurrency guard, a 20 minute job timeout, a bounded retry count, and commits only changed files. There are no additional secrets. The updater fetches only entries explicitly marked `redistribution: "approved"` with declared HTTPS header and data JSON URLs. It caps responses at 2 MB, requires JSON content, rejects credential URLs and cross-origin/non-HTTPS redirects, validates the header data reference and data array, and writes each JSON file via atomic replacement. For an existing mirror, fetch errors leave its last-good files, hash, and success timestamps intact while recording the latest attempt and error. An archive stops fetching after its first successful snapshot. An unsuccessful first fetch stays link-only. A failed approved fetch exits nonzero so Actions reports it.

The standard endpoint layout after an approved acquisition is `/tables/<stable-id>/header.json` and `/tables/<stable-id>/data.json`; the copied BMS table header retains its metadata and points `data_url` (or `dataUrl`) to `data.json`. The catalog `useUrl` then points to the local header endpoint. No chart files, archives, audio, keysounds, video, or game assets are fetched.

## Local checks

Run synthetic updater tests with:

```sh
python -m unittest discover -s scripts -p 'test_*.py'
```

Serve the site with:

```sh
python3 -m http.server 3000
```
