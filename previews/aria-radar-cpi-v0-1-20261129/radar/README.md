# Global Opportunity Radar — local engine (RELEASE-FIVE-20261128, project 4)

Offline CLI that reads a local JSON seed and emits a Markdown/JSON digest.
It performs no network access, no GitHub writes, and no outreach. Every row is
forced to `UNVERIFIED`.

## Files

| File | Purpose |
|---|---|
| `radar_cli.py` | Deterministic CLI: validation, dedupe, priority ordering, digest rendering |
| `seed_opportunities.json` | 19 seed rows (16 unique + 3 deliberate duplicates) from PR #121 comment `7224305711` only |
| `radar_digest.json` | Generated JSON digest |
| `radar_digest.md` | Generated Markdown digest |
| `test_radar_cli.py` | `unittest` suite; 8 tests that run the CLI as a subprocess |
| `test_run_output.txt` | Verbatim output of the test run |
| `STATUS.md` | Honest readiness statement |
| `EVIDENCE.md` | SHA-256 hashes and UTC timestamps |

## Run

```powershell
python radar_cli.py --seed seed_opportunities.json --format both --out-dir .
python -m unittest -v test_radar_cli.py
```

`--format` accepts `json`, `markdown`, or `both` (default `both`). Without
`--out-dir`, the digest is printed to stdout only. Validation failures exit
with code 2 and an error on stderr.

## Rules enforced in code

- Every row must carry `id`, `source_comment_id`, `source_url`, `source_date`,
  `need`, `eligibility`, `priority`, `next_step`, `verification_status`, plus
  `entity` for the dedupe key.
- `source_comment_id` must be `7224305711` and `source_date` must be its local
  record date `2026-11-27T17:20:57Z`.
- `source_url` must be one of the exact URLs transcribed from that comment's
  task text or that comment's local permalink. Bare domains are rejected as
  proof and are never used as source URLs.
- Any seed-supplied verification claim is overridden to `UNVERIFIED`.
- Dedupe key: `sha256(source_comment_id|normalized entity)[:16]`; the row with
  the lowest `id` survives. Ordering: `high`, `medium`, `low`, then `id`
  ascending. Both are independent of input row order.
- No candidate from comment `7125019896` was added: its body is not present in
  the local evidence available here, so no names or URLs could be transcribed.

## CPI-v0.1 — additive local scoring layer (2026-11-29)

`V6_README.md` documents a separate offline, deterministic Corporate Pain Index
scorer (`cpi.py`, `build_v6.py`, `problem_taxonomy.json`, synthetic seed). It does
**not** change the allowlist, dedupe, `UNVERIFIED` gate or any other rule above;
`radar_cli.py` still passes its 8 tests unchanged. The new layer adds 26 local
tests, five synthetic scored rows, and no live connector, receipt, outreach or
send. Evidence and rollback: `V6_EVIDENCE_20261129.json`.
