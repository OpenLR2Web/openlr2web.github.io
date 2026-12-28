# Metadata refresh checkpoint

Repository: `OpenLR2Web/openlr2web.github.io`

Candidate source commit: `b3888ae1f1649faae6ebe3d5aa0d77cc9bfd7413` (parent `d6a4007a76fc37fa325bd05030a4990cf39b56e3`). The candidate remains on `candidate/site-metadata-refresh`; main was read-only checked at the parent commit.

## Targeted archive check

Ran `python3 scripts/sync_tables.py --only criyajuh table-51 obj-seojoon`. This refresh reads standard table header/data metadata only and never follows row links. All three attempts stopped before HTTP because DNS resolution failed in this environment (`Temporary failure in name resolution`). No metadata body was obtained, so the three entries remain unavailable/unverified and no data or source dates were inferred.

The supplied capture references are:

- `criyajuh`: `0b83bfd593c327e065d9ca482824cf838aafc2c0` header; Wayback replay candidate in catalog.
- `table-51`: `f55fa460cbb31078779d33185e7ff741e5208fff` header; Wayback replay candidate in catalog.
- `obj-seojoon`: `03882d74afef024516d89407bd6253f4794cceb5` header; Wayback replay candidate in catalog.

## Unverified K-SPIN data removed

Removed the candidate K-SPIN entry and its local metadata files. Its source URL used a moving GitHub `master` path and had no capture date, so it did not meet the historical snapshot requirement.

## Verification

`python3 -m unittest discover -s scripts -p 'test_*.py'` passed (11 tests). This validates code behavior with synthetic fixtures, not access to the historical archive bodies. Do not deploy the three pending sources as available until metadata-only retrieval can verify matching archived headers and data.
