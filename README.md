# OpenLR2 Web

Static design for the organization site at `https://openlr2web.github.io/`. Serve this directory as the site root:

```sh
python3 -m http.server 3000
```

Open `http://localhost:3000/`. The root contains the landing page, `/tables/` is the catalog preview, and `/game/` is the coming-soon route that the future game can replace. The ZIP can be extracted directly into a Pages publishing root. The included `.nojekyll` keeps the Pages build static.

## Catalog handoff

The four fictional rows are rendered in `tables/index.html` so they remain readable without JavaScript. The filter in `assets/tables.js` reads each row's `data-name` and `data-mode`. Search matches trimmed, case-insensitive name substrings. The preservation selector combines with search, and the result count is announced through a live status.

Suggested v1 contract for the later integration at `/tables/catalog.json`:

```json
{
  "schemaVersion": 1,
  "tables": [
    {
      "id": "stable-id",
      "name": "Display name",
      "mode": "archive",
      "status": "pending",
      "updatedAt": null,
      "useUrl": null,
      "sourceUrl": null
    }
  ]
}
```

- `id` is unique and stable. `name` is the display and search text.
- `mode` is `archive` for a one-time snapshot or `mirror` for the intended weekly refresh. Mode describes the preservation policy.
- `status` is `pending`, `available`, or `unavailable`. `updatedAt` is the capture or refresh time in ISO 8601 UTC, or `null`.
- `useUrl` is the optional published table link, ideally root-relative. Render it only when available and valid. `sourceUrl` is optional source attribution. Render names as text and validate URL schemes before creating links.
- Generate rows before wiring the controls, retaining `data-name` and `data-mode`. Replace demo copy and badges when connecting real data. Handle an empty catalog, a load failure, and a search with no matches as distinct states.

The later data task owns source selection and operations. Its source list is `https://darksabun.club/table/tablelist.html`. The current direction is to archive exoplanet and ribbit-converted tables and mirror most others. This package contains the UI and fictional examples.
