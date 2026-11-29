#!/usr/bin/env python3
"""RELEASE-FIVE-20261128 / project 4: LOCAL Global Opportunity Radar.

Offline, deterministic, seed-driven digest engine. It never fetches a URL,
sends a message, or verifies an opportunity. Every emitted row is forced to
UNVERIFIED. A bare domain is never accepted as proof (or as a source URL).

Usage:
    python radar_cli.py [--seed PATH] [--format {json,markdown,both}]
                        [--out-dir PATH]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

PROJECT = "RELEASE-FIVE-20261128"
COMPONENT = "Global Opportunity Radar (local seed engine)"
MODE = "LOCAL_SEED_ONLY"

# The nine fields required on every opportunity row.
MANDATORY_FIELDS = (
    "id",
    "source_comment_id",
    "source_url",
    "source_date",
    "need",
    "eligibility",
    "priority",
    "next_step",
    "verification_status",
)
# Extra field needed for a deterministic dedupe key.
ENTITY_FIELD = "entity"

PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}
PRIORITY_ORDER = ("high", "medium", "low")
UNVERIFIED = "UNVERIFIED"

# Transcribed from LOCAL PR #121 task text only (comment 7224305711, body held
# in github_task_evidence.txt / github_diag_evidence.json in this workspace).
# The comment permalink is the local record's html_url for that same comment.
ALLOWED_SOURCE_COMMENT_IDS = frozenset({
    "7224305711", "7236758045", "7236778052", "7237002713",
})
SOURCE_DATE_BY_COMMENT = {
    "7224305711": "2026-11-27T17:20:57Z",
    "7236758045": "2026-11-28T08:42:31Z",
    "7236778052": "2026-11-28T08:44:21Z",
    "7237002713": "2026-11-28T09:05:05Z",
}
ALLOWED_SOURCE_URLS = frozenset(
    {
        "https://www.wam.ae/en/article/c2r7jel-billion-followers-summit-national-media-authority",
        "https://www.wam.ae/en/article/c3fmbfz-7000-entrepreneurs-creators-register-interest",
        "https://www.1billionsummit.com/100dreams",
        "https://www.simonsquibb.com/media-contact",
        "https://creatorshq.com/contact-us/",
        "https://www.nma.gov.ae/en/contact-us",
        "https://joindream.com/100dreams",
        "https://github.com/naseebalawi-tech/manarat-engineering/pull/121#issuecomment-7224305711",
        # V5 documented team sources. These are provenance allowlist entries,
        # not claims of verified commercial need; every row stays UNVERIFIED.
        "https://www.workspace.co.uk/faqs",
        "https://www.workspace.co.uk/contact-us",
        "https://www.regus.com/en/contact-form-v8",
        "https://www.orega.com/availability",
        "https://www.orega.com/contact",
        "https://www.theofficegroup.com/contact",
        "https://www.flexspace.co.uk/how-it-works/",
        "https://bruntwood.co.uk/spaces-and-services/",
        "https://github.com/naseebalawi-tech/manarat-engineering/pull/121#issuecomment-7236758045",
        "https://github.com/naseebalawi-tech/manarat-engineering/pull/121#issuecomment-7236778052",
        "https://github.com/naseebalawi-tech/manarat-engineering/pull/121#issuecomment-7237002713",
    }
)
# NOTE: "https://www.1billionsummit.com/" appears in the task text as a bare
# domain. It is deliberately NOT in ALLOWED_SOURCE_URLS: a bare domain is not
# proof and is not used here as a source URL.

DEFAULT_SEED = Path(__file__).resolve().with_name("seed_opportunities.json")


class SeedValidationError(ValueError):
    """Raised when a seed row violates the local-only allowlist or schema."""


def is_bare_domain(url: str) -> bool:
    """True for http(s) URLs with no path (e.g. https://example.com)."""
    parts = urlsplit(url.strip())
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        return True
    return parts.path.strip("/") == ""


def _normalize_entity(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def dedupe_key(row: dict) -> str:
    """Stable key: sha256(source_comment_id|normalized entity), truncated."""
    raw = f"{row['source_comment_id']}|{_normalize_entity(row['entity'])}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def load_seed(path: Path) -> list:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise SeedValidationError(f"cannot read seed {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise SeedValidationError(f"invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, list) or not data:
        raise SeedValidationError("seed must be a non-empty JSON array of rows")
    return data


def validate_rows(rows: list) -> None:
    errors: list[str] = []
    seen_ids: set[str] = set()
    for index, row in enumerate(rows):
        label = f"row {index}"
        if not isinstance(row, dict):
            errors.append(f"{label}: must be a JSON object")
            continue
        for field in MANDATORY_FIELDS + (ENTITY_FIELD,):
            value = row.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{label}: missing or empty field '{field}'")
        row_id = row.get("id")
        if isinstance(row_id, str) and row_id.strip():
            if row_id in seen_ids:
                errors.append(f"{label}: duplicate id '{row_id}'")
            seen_ids.add(row_id)
        if not _normalize_entity(str(row.get("entity") or "")):
            errors.append(f"{label}: entity has no alphanumeric characters")
        comment_id = row.get("source_comment_id")
        if comment_id not in ALLOWED_SOURCE_COMMENT_IDS:
            errors.append(
                f"{label}: source_comment_id '{comment_id}' is not in the "
                "PR #121 task-text allowlist {7224305711}"
            )
        url = row.get("source_url")
        if isinstance(url, str):
            if is_bare_domain(url):
                errors.append(f"{label}: bare domain is not proof: '{url}'")
            elif url not in ALLOWED_SOURCE_URLS:
                errors.append(
                    f"{label}: source_url '{url}' is not transcribed from "
                    "PR #121 task text"
                )
        expected_date = SOURCE_DATE_BY_COMMENT.get(comment_id)
        if expected_date and row.get("source_date") != expected_date:
            errors.append(
                f"{label}: source_date must be {expected_date} for comment "
                f"{comment_id}"
            )
        if row.get("priority") not in PRIORITY_RANK:
            errors.append(
                f"{label}: priority must be one of {sorted(PRIORITY_RANK)}"
            )
    if errors:
        raise SeedValidationError("; ".join(errors))


def deduplicate(rows: list) -> tuple[list[dict], list[str]]:
    """Keep lowest id per dedupe key; report all suppressed ids.

    Grouping and sorting make the result independent of input row order.
    """
    groups: dict[str, list[dict]] = {}
    for row in rows:
        groups.setdefault(dedupe_key(row), []).append(row)
    kept: list[dict] = []
    suppressed: list[str] = []
    for key in sorted(groups):
        group = sorted(groups[key], key=lambda item: item["id"])
        kept.append(group[0])
        suppressed.extend(item["id"] for item in group[1:])
    return kept, sorted(suppressed)


def build_digest(rows: list) -> dict:
    seed_count = len(rows)
    unique_rows, suppressed = deduplicate(rows)
    unique_rows.sort(key=lambda r: (PRIORITY_RANK[r["priority"]], r["id"]))
    out_rows = []
    for row in unique_rows:
        out_rows.append(
            {
                "id": row["id"],
                "entity": row[ENTITY_FIELD],
                "source_comment_id": row["source_comment_id"],
                "source_url": row["source_url"],
                "source_date": row["source_date"],
                "need": row["need"],
                "eligibility": row["eligibility"],
                "priority": row["priority"],
                "next_step": row["next_step"],
                # Hard override: no seed may claim verification locally.
                "verification_status": UNVERIFIED,
                "dedupe_key": dedupe_key(row),
            }
        )
    counts = {
        name: sum(1 for r in out_rows if r["priority"] == name)
        for name in PRIORITY_ORDER
    }
    return {
        "project": PROJECT,
        "component": COMPONENT,
        "mode": MODE,
        "verification_policy": (
            "All rows UNVERIFIED. No web fetch, receipt, connector, or send "
            "exists in this local environment."
        ),
        "bare_domain_policy": (
            "Bare domains are not proof and are not accepted as source URLs."
        ),
        "source_comments_allowed": sorted(ALLOWED_SOURCE_COMMENT_IDS),
        "source_dates": dict(SOURCE_DATE_BY_COMMENT),
        "summary": {
            "seed_rows": seed_count,
            "unique_rows": len(out_rows),
            "duplicates_suppressed": len(suppressed),
            "priority_counts": counts,
        },
        "deduplication": {
            "key": "sha256(source_comment_id|normalized entity)[:16]",
            "representative_rule": "lowest id per dedupe key",
            "suppressed_ids": suppressed,
        },
        "priority_order": {
            "order": list(PRIORITY_ORDER),
            "tie_break": "id ascending",
        },
        "rows": out_rows,
    }


def render_json(digest: dict) -> str:
    return json.dumps(digest, ensure_ascii=False, indent=2) + "\n"


def _cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def render_markdown(digest: dict) -> str:
    s = digest["summary"]
    lines = [
        f"# Global Opportunity Radar — local digest ({PROJECT})",
        "",
        f"- Mode: `{digest['mode']}`",
        "- Engine: **READY_LOCAL** (offline CLI, deterministic, tested)",
        "- Live radar/opportunity data: **NOT READY** until links are verified "
        "and a connector exists",
        f"- Verification: {digest['verification_policy']}",
        f"- Bare domains: {digest['bare_domain_policy']}",
        f"- Source comment(s): {', '.join(digest['source_comments_allowed'])} "
        f"({digest['source_dates']['7224305711']})",
        "",
        "## Summary",
        "",
        f"- Seed rows: {s['seed_rows']}",
        f"- Unique rows: {s['unique_rows']}",
        f"- Duplicates suppressed: {s['duplicates_suppressed']}",
        "- Priority counts: "
        + " · ".join(f"{k} {v}" for k, v in s["priority_counts"].items()),
        "- Priority order: high → medium → low, then `id` ascending",
        "- Dedupe key: "
        + digest["deduplication"]["key"]
        + "; representative: "
        + digest["deduplication"]["representative_rule"],
        "- Suppressed ids: "
        + (", ".join(f"`{i}`" for i in digest["deduplication"]["suppressed_ids"]) or "none"),
        "",
        "## Rows (ordered by priority; every row UNVERIFIED)",
        "",
        "| id | entity | priority | source_comment_id | source_url | "
        "source_date | need | eligibility | next_step | verification_status |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in digest["rows"]:
        lines.append(
            "| "
            + " | ".join(
                _cell(row[field])
                for field in (
                    "id",
                    "entity",
                    "priority",
                    "source_comment_id",
                    "source_url",
                    "source_date",
                    "need",
                    "eligibility",
                    "next_step",
                    "verification_status",
                )
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "No row above is a verified opportunity. Source URLs are pointers "
            "to task-text locations, not evidence of a live need, channel, or "
            "receipt. No outreach was sent.",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=Path, default=DEFAULT_SEED)
    parser.add_argument(
        "--format", choices=("json", "markdown", "both"), default="both"
    )
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args(argv)

    try:
        rows = load_seed(args.seed)
        validate_rows(rows)
    except SeedValidationError as exc:
        print(f"SEED VALIDATION ERROR: {exc}", file=sys.stderr)
        return 2

    digest = build_digest(rows)
    chunks: list[str] = []
    if args.format in ("json", "both"):
        chunks.append(render_json(digest).rstrip("\n"))
    if args.format in ("markdown", "both"):
        chunks.append(render_markdown(digest).rstrip("\n"))
    if chunks:
        print("\n\n".join(chunks))

    if args.out_dir is not None:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        if args.format in ("json", "both"):
            target = args.out_dir / "radar_digest.json"
            target.write_text(render_json(digest), encoding="utf-8")
            print(f"wrote {target}", file=sys.stderr)
        if args.format in ("markdown", "both"):
            target = args.out_dir / "radar_digest.md"
            target.write_text(render_markdown(digest), encoding="utf-8")
            print(f"wrote {target}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
