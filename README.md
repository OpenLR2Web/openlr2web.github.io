# OpenLR2 Web

Static site for `https://openlr2web.github.io/`. Published routes are `/`, `/tables/`, and `/game/`; the complete source listing is `/tables/catalog.json`.

## Table catalog and metadata policy

The catalog comes from the [DARKSABUN Table List](https://darksabun.club/table/tablelist.html) and preserves its names, category, classification, symbols, comments, dates, and canonical source URLs. The December 28 source repair adds PASTORAL(UPPER), sets the twelve supplied replacement sources to one-time archive policy, and preserves their previous URLs for attribution. It also labels the four primary tables explicitly (Normal 1, Insane 1, Normal 2, Insane 2). The Normal 2 table is `new-generation` (▽), not the separate Personal custom table `table-53` (c☆). `displayName` is presentation-only and the canonical `name` and `symbol` remain distinct. The official STELLAVERSE link list matches the existing official family routes; four dead legacy DP Satellite Recommended variants now link to the authoritative recommended table without pretending to be four equivalent metadata snapshots. Community extensions with distinct metadata remain distinct.

For each table the updater follows only a standard `<meta name="bmstable" content="…">` header reference, then the standard header’s declared `data_url`. JSON inside a data table is retained as table/course metadata. The updater never follows row `url`, `url_diff`, video, pack, chart, or other payload fields. It does not download BMS charts, song archives, music, keysounds, videos, or game assets. HTTP requests use only credential-free public HTTP(S), reject private-address resolution and media-file suffixes, honor `robots.txt`, check explicit redistribution prohibitions on the landing page and linked license/terms pages, and enforce bounded response sizes and per-host pacing.

Each successful table has a standard entry page at `/tables/<stable-id>/` with a `bmstable` meta reference, a stable `header.json`, and a local hash-addressed `data-<hash>.json`. Header/data hashes, canonical source header/data URLs, success/update timestamps, and ETag/Last-Modified validators are recorded in the catalog. On refresh, new data is written under an immutable filename before atomically replacing the local header; failed refreshes preserve the last good files and success timestamp. Archives are never refreshed after their first successful snapshot. Transient errors preserve verified local metadata as an available last-good snapshot with `sourceStatus` and `lastError` visible; explicit restrictions remain restricted. The catalog offers separate Open Mirror/Open Snapshot and Open Source buttons. Supplied archived source replacements use immutable archive replay URLs for relative metadata references; no live source is substituted for a missing capture. Direct standard JSON headers are accepted, and direct JSON arrays/public CSV are accepted only when they provide actual MD5 and level values, with an explicitly generated local header rather than invented chart identities. `--only` restricts a refresh to named stable IDs.

The catalog preserves the registry's `tag1` as its key-mode category and `tag2` as `classification`. The current registry uses these exact `tag2` values: `Personal` (177), `Self-made Chart Only` (135), `General` (82), `Chart Event` (48), `BMS Event` (9), and `Uploader` (6). The General, Chart Event, and BMS Event filters are checked by default, showing 139 rows. Personal (177) and Self-made Chart Only (135) are unchecked by default. **Others** is unchecked and contains Uploader (6) plus any unknown future classification value; no unknown values appear in this snapshot. There were no Japanese `tag2` variants in the current registry snapshot. These controls filter the existing `tag2` classification independently from `tag1` key-mode categories, archive/mirror policy, metadata files, and endpoints. Enabling every classification shows all 457 rows. The weekly updater preserves `classification` and writes per-table entry pages only; it does not regenerate `/tables/index.html` or the shared catalog viewer.

## GitHub Actions refresh and Pages deployment

`.github/workflows/table-metadata.yml` runs Mondays at 03:00 UTC and supports manual dispatch. Manual runs offer deploy-only (the default, suitable for the first publication), sample (five eligible rows), and full refresh modes. One guarded workflow fetches metadata, records source failures, commits changed catalog/snapshots with the repository `GITHUB_TOKEN`, prepares the exact static tree, and deploys that artifact in the same workflow. This direct artifact deploy is necessary because [GitHub documents that `GITHUB_TOKEN` pushes do not start a Pages build](https://docs.github.com/en/actions/concepts/security/github_token). The workflow uses the [official custom Pages workflow actions](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages). The refresh job has only `contents: write`; the deploy job has `contents: read`, `pages: write`, and `id-token: write`. There are no user secrets or write tokens passed between jobs. The workflow does not use a push trigger, so its own metadata commit cannot create a loop.

**Repository setting required before enabling scheduled publication:** GitHub Pages must use **GitHub Actions** as its publishing source for the deploy job. The repository has already deployed successfully with that setting, including the first scheduled refresh on December 28. Source failures are reported separately without dropping verified local snapshots.

## Local checks

Run synthetic updater tests with:

```sh
python -m unittest discover -s scripts -p 'test_*.py'
```

Serve the site locally with:

```sh
python3 -m http.server 3000
```
