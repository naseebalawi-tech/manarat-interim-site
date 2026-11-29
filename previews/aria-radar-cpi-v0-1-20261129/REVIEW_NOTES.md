# ARIA review notes — CPI-v0.1 local bundle (audit-corrected)

- Review branch: `preview/aria-radar-cpi-v0-1-20261129` (unlisted, **not access-controlled**; anyone with the link can read it).
- Unlisted index: https://htmlpreview.github.io/?https://github.com/naseebalawi-tech/manarat-interim-site/blob/preview/aria-radar-cpi-v0-1-20261129/previews/aria-radar-cpi-v0-1-20261129/PREVIEW_INDEX.html
- ZIP download: https://raw.githubusercontent.com/naseebalawi-tech/manarat-interim-site/preview/aria-radar-cpi-v0-1-20261129/previews/aria-radar-cpi-v0-1-20261129/CPI_V6_REVIEW_BUNDLE_20261129.zip
- This is a **local engine review package**, not a live radar, not a hosted service and not permission to contact any company.
- Tests shipped: 8 existing radar tests + 26 new CPI tests = 34. Expected result: 34/34 OK.
- Expected scored rows: 5 synthetic rows; `rows_with_contact_permission: 0`.
- Ledger before this review-bundle change: `145773153bfb225e5b805ae8b5ced51097522b16462be3273b769797d8f9fae0`.
- Backups before this change: `backups/RADAR_CPI_REVIEW_BUNDLE_PRE_20261129T113801Z/MANIFEST.json` SHA-256 `96928c4bfbbc64cffa11ef2683961a5c09893c0a74b95d5a11d780237a08a5f3`; pre-audit-fix snapshot `backups/RADAR_CPI_REVIEW_BUNDLE_FIX_PRE_20261129T114613Z/MANIFEST.json` SHA-256 `acb42a0c745f793005af0f295cd93d73777aac19a4d0c2f61821d115467e068c`.
- Rollback: restore branch ref to commit `402634436588621eb1a91a5019aa4c2f3d35ab71`; restore `ROOTFIX_V1_CHANGE_LEDGER.md` from the first backup; remove the additive local bundle folder.
- Live `offers.html` stays `c18fc1c712dc9383ac29f9d26051ca6b3e2cdcb593dddc30ee13b32a5651a0c0`; engineering `main` stays `03b3dc1fb8e63abf3200a7d44db32969b9cd9ec8`.
- No client contact, no email send, no Ads/DNS/mail/billing/provider mutation, no spend.
- Browser note: the htmlpreview wrapper may request `/favicon.ico` and log a 404 for it; no bundle-originated console error was observed.

## What the independent audit changed in this revision

- `radar/STATUS.md` was **removed** from the bundle: it contained client-thread history, follow-up instructions and a live Cloud Run endpoint that are not needed to rerun or rebuild the engine. The source file was not modified.
- `radar/V6_EVIDENCE_20261129.json` in this bundle is a **path-redacted copy**: local Windows user-directory prefixes were replaced by `REPO_ROOT/`. Original hash `e5d5de920af971c62345849e539c97586ef9dbaba8a13842596a86d84e850ec3`; redacted hash `17e29a5f1fdb0eb4284b406d167928d17fb76a10650e78e4e21d5ca65cac2fb5`. All hashes, gates and results inside it are unchanged.
- The two quick links in `PREVIEW_INDEX.html` now point to `radar/V6_EVIDENCE_20261129.json` and `radar/V6_TEST_OUTPUT.txt`, matching the actual bundle paths.
- The historical V5 fixture files (`seed_opportunities.json`, `radar_digest.*`) are copied **unchanged** so ARIA can rerun the exact 8-test suite. Public names/roles quoted from local task-text comments are fixture labels only: no private contact details, no private thread content, no send authorisation and no live endpoint. The CPI-specific seed is entirely synthetic with `.invalid` URLs.

## Deterministic ZIP rebuild recipe

From the extracted bundle root, with the same 20 entries (all packaged files except the ZIP itself and `RADAR_CPI_REVIEW_MANIFEST.json`) in sorted order, fixed `1980-01-01` timestamps, mode `0644`, `create_system=3`, deflate level 9 and no extra fields:

```python
import pathlib, zipfile
root = pathlib.Path('.')
rels = sorted(
    p.relative_to(root).as_posix() for p in root.rglob('*')
    if p.is_file() and p.name not in {
        'CPI_V6_REVIEW_BUNDLE_20261129.zip',
        'RADAR_CPI_REVIEW_MANIFEST.json',
    }
)
with zipfile.ZipFile('CPI_V6_REVIEW_BUNDLE_20261129.zip', 'w',
                     compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
    for rel in rels:
        path = root / rel
        info = zipfile.ZipInfo(rel, date_time=(1980, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.create_system = 3
        info.external_attr = 0o644 << 16
        archive.writestr(info, path.read_bytes())
```
Exact rule used to produce the shipped archive: iterate `sorted(all packaged relative paths)`; for each, create `zipfile.ZipInfo(rel, date_time=(1980, 1, 1, 0, 0, 0))`, set `compress_type=zipfile.ZIP_DEFLATED`, `create_system=3`, `external_attr=0o644 << 16`, then `archive.writestr(info, path.read_bytes())` with `ZipFile(..., 'w', compression=ZIP_DEFLATED, compresslevel=9)`. Rebuilding with this recipe reproduced the archive hash byte-for-byte.
