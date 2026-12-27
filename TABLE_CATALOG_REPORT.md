# OpenLR2 Web table metadata implementation report

## Source and classifications

Based on design commit `955cbe47bc9661b16004bb4d3625d83d314df432` in `OpenLR2Web/openlr2web.github.io`. The homepage and `/`, `/tables/`, `/game/` routes remain. The demo rows are replaced by the real list from the [DARKSABUN Table List](https://darksabun.club/table/tablelist.html) and the public table registry endpoint advertised by that page.

The catalog has 457 stable, unique entries: SP 319, DP 49, PMS 23, EVENT 57, etc 9. Source names, canonical URLs, classification, symbol, comments, dates, and attribution are retained. The source metadata marks 36 rows exactly “Converted by Ribbit”; 4 names contain EXOPLANET. Those 40 are archives; the other 417 are mirrors.

For each row the updater checks the landing page and linked license/terms pages (where exposed), then follows only the standard `bmstable` meta reference and the header’s declared `data_url`. It never fetches row `url`, `url_diff`, video, pack, chart, or media targets. No BMS charts, song archives, audio, keysounds, video, or game assets were fetched. Six entries were blocked by explicit robots/access policy; no explicit textual redistribution ban matched in the accessible landing/terms pages. Source rows whose landing pages could not be reached remain marked unverified.

## Snapshot results

At this pass, 414 rows have valid local snapshots: 38 archives and 376 mirrors. The other 43 are transparent source states: 31 unavailable, 6 restricted, and 6 link-only because no standard header was found. The active local data JSON payloads total 178,043,826 bytes (about 169.8 MiB); the `tables/` tree totals 180,091,009 bytes. Each successful row has `/tables/<stable-id>/index.html`, `/tables/<stable-id>/header.json`, and a hash-addressed local `data-<hash>.json`. Each entry page has the standard `bmstable` meta reference; the local header points to the matching data file.

**Unavailable (31):**

- HTTP 404 (17): 同梱発狂難易度表, BMS削除曲難易度表, Criyajuh差分難易度表, K-SPIN発狂難易度表, Luminous (only rejected), Luminous (only voting), obj.seojoon, Overjoy, オオニシ杯難易度表, かに隔離差分難易度表, ディレイ難易度表, ぬるぬる難易度表, DP Satellite Recommend EASY, DP Satellite Recommend FC, DP Satellite Recommend HARD, DP Satellite Recommend NORMAL, たんぱつ難易度表 +.
- DNS resolution failed (4): Atharnal BMS TABLE(AT), ERiNGI難易度表, Starfox, 酸素PMS難易度表.
- HTTP 400 (4): EGRETjoy, obj.にゃむ難易度表, skar難易度表, tinniturjoy.
- The declared JSON endpoint returned HTML (3): 200BPMやる用, Solomon登載前, Tristan97 Normal Table.
- Timed out after three attempts (2): 所持差分一覧表(pt), GENOCIDE新規提案一覧表.
- Invalid JSON (1): ATOM難易度表(DP).

Two archives remain unavailable: BMS削除曲難易度表 (404) and GENOCIDE新規提案一覧表 (timeout). They have no fabricated snapshot and remain eligible for a later first successful fetch.

**Restricted (6):** five were disallowed by robots/access policy (Limite SP差分, DP Overjoy, DP Overjoy Mirror, Limite差分 発狂DP, LNPMS難易度); 差分置き場 returned HTTP 403. Their table payloads were not fetched.

**Link-only (6):** no standard `bmstable` meta reference was found for 差分アップローダー難易度表, 発狂DP難易度表, δ難易度表, δ難易度表（投票曲）, Δx難易度表, or BMSかん字ドリル 2年生. Their original source URLs remain visible.

## Updater and deployment

The updater enforces public credential-free HTTP(S), public-address resolution, robots rules, per-host pacing, timeouts, retry budget, response caps (8 MB landing HTML, 256 KB header JSON, 16 MB data JSON), JSON/content-type/schema checks, and ETag/Last-Modified conditional requests. It uses no secrets. Successful snapshots use immutable data filenames and atomically replace the stable header last. Archive rows stop after first success. Failed mirror refreshes preserve the existing data/header and last success time. No commit is made when a repeat run detects no state or content change.

The workflow schedule is Monday 03:00 UTC. Manual dispatch has `deploy-only` (default, publishes existing snapshots without fetching sources), `sample` (five eligible source rows), and `full` modes. It uses the same workflow run to commit changed data and deploy the static Pages artifact, avoiding reliance on a push-triggered Pages build (GitHub says pushes made with `GITHUB_TOKEN` do not start Pages builds). Refresh permissions are only `contents: write`; deployment permissions are `contents: read`, `pages: write`, `id-token: write`. The workflow has a concurrency guard and no push trigger.

GitHub Pages must publish from **GitHub Actions** for the artifact deploy job to work. The initial manual dispatch is deploy-only so it publishes the already validated snapshots without refetching every source. A subsequent sample dispatch can exercise the refresh-and-deploy chain across five eligible rows.

## Verification

- Seven synthetic updater tests passed, covering URL/media guards, `bmstable` discovery, rights detection, standard header/data validation, ETag 304 no-op behavior, last-good preservation, and archive immutability.
- All 414 successful local routes were tested through local HTTP: entry HTML, standard header JSON, referenced data JSON, content types, and schema all passed.
- Chromium: 457 rows load with no page errors; search finds 4 EXOPLANET names; archive filter returns 40; DP filter returns 49; empty-state reset restores 457; 360 px viewport has no horizontal overflow.
- `git diff --check`, Python compilation, and workflow YAML parsing passed. A fresh staged Pages artifact is about 49 MiB zipped, well below GitHub's documented 10 GB artifact limit. The static tree contains only HTML, CSS, JavaScript, and table JSON; no chart, audio, video, archives, or credentials.
- Published by fast-forwarding `main` from design commit `955cbe47bc9661b16004bb4d3625d83d314df432` to `85a167b2ed25f02e45893a40a6db28773809ce20`. The three table commits have author and committer `Doki <dokishep@gmail.com>`.
- Existing GitHub Pages branch deployment succeeded for run `52159247331`: https://github.com/OpenLR2Web/openlr2web.github.io/actions/runs/52159247331. Live home and `/tables/` load over HTTPS. All 414 live standard `bmstable` entry pages, header JSON, and referenced data JSON were fetched, parsed, schema-checked, and compared against catalog SHA-256 values; zero failures. Live catalog state is 457 total: 414 available (38 archived, 376 weekly mirrors), 31 unavailable, 6 restricted, and 6 link-only.
- The Pages publishing setting remains `legacy` (`main` branch, `/`). An authorized request to change it to GitHub Actions was rejected by the connected GitHub integration with HTTP 403, `Resource not accessible by integration`. No Actions dispatch was attempted because artifact deployment would be blocked while that setting remains legacy. The metadata workflow is committed, but its scheduled/manual artifact deploy will require an organization admin path that can update Pages settings. The already live branch deployment is healthy.
