# OpenLR2 Web

Static site for `https://openlr2web.github.io/`. Published routes are `/`, `/tables/`, and `/game/`; the complete source listing is `/tables/catalog.json`.

## Table catalog and metadata policy

The catalog comes from the [DARKSABUN Table List](https://darksabun.club/table/tablelist.html) and preserves its names, category, classification, symbols, comments, dates, and canonical source URLs. It contains 457 rows: 319 SP, 49 DP, 23 PMS, 57 EVENT, and 9 etc. Forty rows are archives (36 comments exactly say “Converted by Ribbit” and 4 names contain “EXOPLANET”); the remaining 417 rows are intended weekly mirrors. In the current snapshot, 414 entries have local metadata (38 archives and 376 mirrors); 31 are unavailable, 6 are restricted by robots/access denial, and 6 have no standard endpoint.

For each table the updater follows only a standard `<meta name="bmstable" content="…">` header reference, then the standard header’s declared `data_url`. JSON inside a data table is retained as table/course metadata. The updater never follows row `url`, `url_diff`, video, pack, chart, or other payload fields. It does not download BMS charts, song archives, music, keysounds, videos, or game assets. HTTP requests use only credential-free public HTTP(S), reject private-address resolution and media-file suffixes, honor `robots.txt`, check explicit redistribution prohibitions on the landing page and linked license/terms pages, and enforce bounded response sizes and per-host pacing.

Each successful table has a standard entry page at `/tables/<stable-id>/` with a `bmstable` meta reference, a stable `header.json`, and a local hash-addressed `data-<hash>.json`. Header/data hashes, canonical source header/data URLs, success/update timestamps, and ETag/Last-Modified validators are recorded in the catalog. On refresh, new data is written under an immutable filename before atomically replacing the local header; failed refreshes preserve the last good files and success timestamp. Archives are never refreshed after their first successful snapshot. Rows with a denied robots rule, explicit restriction, unreachable source, or missing standard header remain visibly classified as restricted, unavailable, or link-only and retain a link to the original source.

The catalog preserves the registry's `tag1` as its key-mode category and `tag2` as `classification`. The current registry uses these exact `tag2` values: `Personal` (177), `Self-made Chart Only` (135), `General` (82), `Chart Event` (48), `BMS Event` (9), and `Uploader` (6). The General, Chart Event, and BMS Event filters are checked by default, showing 139 rows. Personal (177) and Self-made Chart Only (135) are unchecked by default. **Others** is unchecked and contains Uploader (6) plus any unknown future classification value; no unknown values appear in this snapshot. There were no Japanese `tag2` variants in the current registry snapshot. These controls filter the existing `tag2` classification independently from `tag1` key-mode categories, archive/mirror policy, metadata files, and endpoints. Enabling every classification shows all 457 rows. The weekly updater preserves `classification` and writes per-table entry pages only; it does not regenerate `/tables/index.html` or the shared catalog viewer.

## GitHub Actions refresh and Pages deployment

`.github/workflows/table-metadata.yml` runs Mondays at 03:00 UTC and supports manual dispatch. Manual runs offer deploy-only (the default, suitable for the first publication), sample (five eligible rows), and full refresh modes. One guarded workflow fetches metadata, records source failures, commits changed catalog/snapshots with the repository `GITHUB_TOKEN`, prepares the exact static tree, and deploys that artifact in the same workflow. This direct artifact deploy is necessary because [GitHub documents that `GITHUB_TOKEN` pushes do not start a Pages build](https://docs.github.com/en/actions/concepts/security/github_token). The workflow uses the [official custom Pages workflow actions](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages). The refresh job has only `contents: write`; the deploy job has `contents: read`, `pages: write`, and `id-token: write`. There are no user secrets or write tokens passed between jobs. The workflow does not use a push trigger, so its own metadata commit cannot create a loop.

**Repository setting required before enabling scheduled publication:** GitHub Pages must use **GitHub Actions** as its publishing source for the deploy job. The existing published site has not been changed by this local implementation. A repository administrator must review and switch the Pages publishing source before the Pages deployment job is enabled; this setting change and the first manual dispatch are pending review.

## Local checks

Run synthetic updater tests with:

```sh
python -m unittest discover -s scripts -p 'test_*.py'
```

Serve the site locally with:

```sh
python3 -m http.server 3000
```
