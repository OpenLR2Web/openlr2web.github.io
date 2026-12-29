# OpenLR2 Web site

Static GitHub Pages site: [openlr2web.github.io](https://openlr2web.github.io/). This repository publishes `/` and `/tables/`. The `/game/` route is the separate project Pages site from [OpenLR2Web/game](https://github.com/OpenLR2Web/game); the root-site workflow does not package a local game directory. The table catalog is available at `/tables/catalog.json` and the browser view at `/tables/`.

## Table catalog

The catalog follows the [DARKSABUN Table List](https://darksabun.club/table/tablelist.html). Stable IDs, source URLs, classifications, symbols, and table metadata are preserved in `tables/catalog.json` and the per-table folders. The page searches table names and filters by preservation policy, key-mode category, and source classification. Each row identifies its source status and links to the original source; when local metadata is available it also links to the local table page.

`archive` entries are one-time snapshots. `mirror` entries are eligible for weekly metadata refresh. The catalog contains chart metadata only; the site does not load chart files, music, video, images, or other media. Catalog update behavior and synthetic tests are in `scripts/sync_tables.py` and `scripts/test_sync_tables.py`.

Each table page uses a standard `bmstable` reference to a stable local header. Successful data snapshots use immutable hash-addressed filenames. The updater follows the standard header reference and its `data_url`; it does not follow chart-row URLs. It uses bounded, credential-free public HTTP(S) requests, honors `robots.txt`, checks explicit redistribution restrictions, and preserves the last good local snapshot after transient errors. Archives are not refreshed after their first successful capture. The site credits the DARKSABUN list for table names and source links.

## Refresh and publish

`.github/workflows/table-metadata.yml` runs every Monday at 03:00 UTC and supports manual runs. Manual modes are `deploy-only`, `sample` (five eligible rows), and `full`. `tables/source-supplement.json` keeps supported public sources that are absent from the DARKSABUN list in weekly runs. GitHub Pages must use **GitHub Actions** as its source. The workflow tests the updater, optionally refreshes metadata, prepares one static artifact, and deploys that artifact. The workflow reports refresh failures and keeps verified local metadata.

To update selected stable IDs locally:

```sh
python scripts/sync_tables.py --only table-id another-table-id
```

To run the synthetic updater tests:

```sh
python -m unittest discover -s scripts -p 'test_*.py' -v
```

To inspect the static site locally:

```sh
python3 -m http.server 3000
```

Then open `http://localhost:3000/`, `/tables/`, or `/game/`.
