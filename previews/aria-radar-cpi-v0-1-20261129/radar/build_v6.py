#!/usr/bin/env python3
"""Build the offline CPI-v0.1 opportunity digest from a synthetic seed.

No network, no fetch, no send, no GitHub write. Outputs are deterministic:
identical seed bytes and taxonomy bytes always produce identical output bytes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import cpi

HERE = Path(__file__).resolve().parent
DEFAULT_SEED = HERE / "signals_v6_seed.json"
DEFAULT_TAXONOMY = HERE / "problem_taxonomy.json"
DEFAULT_OUT = HERE / "V6_OUT"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def pretty_json(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def compact_json(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"


def cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def build(seed_path: Path, taxonomy_path: Path) -> tuple[dict, list[dict], dict]:
    taxonomy = cpi.load_taxonomy(taxonomy_path)
    signals = json.loads(seed_path.read_text(encoding="utf-8"))
    cpi.validate_signals(signals, taxonomy)

    groups: dict[tuple[str, str], list[dict]] = {}
    for signal in signals:
        key = (signal["entity_id"], signal["problem_id"])
        groups.setdefault(key, []).append(signal)

    rows = [
        cpi.score_cpi(signals_for_group, taxonomy)
        for _, signals_for_group in sorted(groups.items())
    ]
    rows.sort(key=lambda r: (-r["cpi"], r["entity_id"], r["problem_id"], r["row_sha256"]))

    trace = {
        "cpi_version": cpi.CPI_VERSION,
        "mode": cpi.MODE,
        "receipt_note": (
            "Seed URLs and content_sha256 values are synthetic placeholders; "
            "no URL was fetched and no receipt was produced in this environment."
        ),
        "scoring_inputs": [
            {
                "signal_id": s["signal_id"],
                "entity_id": s["entity_id"],
                "problem_id": s["problem_id"],
                "source_id": s["source_id"],
                "signal_type": s["signal_type"],
                "component": cpi.SIGNAL_COMPONENT[s["signal_type"]],
                "raw_value": s["raw_value"],
                "age_days": s["age_days"],
                "reliability": s["reliability"],
                "freshness": round(cpi.freshness(s["age_days"]), 6),
                "adjusted_value": cpi.adjusted_value(s),
            }
            for s in sorted(signals, key=lambda item: item["signal_id"])
        ],
        "component_maxima_by_row": {
            r["entity_id"] + "|" + r["problem_id"]: r["component_scores"] for r in rows
        },
    }

    digest = {
        "project": "RELEASE-FIVE-20261128",
        "component": "Global Opportunity Radar / Corporate Pain Index",
        "cpi_version": cpi.CPI_VERSION,
        "mode": cpi.MODE,
        "status": "INTERNAL_PROPOSED_NOT_GLOBALLY_VALIDATED",
        "verification_policy": (
            "Every row is UNVERIFIED. No web fetch, receipt, connector, "
            "outreach or send exists in this local environment."
        ),
        "receipt_note": trace["receipt_note"],
        "bare_domain_policy": "Bare domains are not proof and are rejected as signal URLs.",
        "trends_policy": (
            "Google Trends is relative search interest (0-100), not pain severity; "
            "it maps only to complaint_frequency."
        ),
        "confidence_policy": (
            "high = >=2 distinct sources AND >=1 strong source AND all signals <=45 days old; "
            "medium = >=1 strong source OR >=2 distinct sources; low = otherwise."
        ),
        "gate_policy": (
            "CPI>=80 AND confidence=high => HIGH_PRIORITY_REVIEW_ONLY; "
            "CPI>=80 with any other confidence => mandatory MONITOR_VERIFY downgrade; "
            "60-79 => QUALIFY_FURTHER; 40-59 => MONITOR; <40 => LOW_PRIORITY; "
            "non-saleable problem => NO_FIT. Score never grants contact permission."
        ),
        "contact_policy": "no_contact=true and contact_authorization=NOT_GRANTED for every row.",
        "live_connector": "NOT_PRESENT",
        "outreach": "NOT_SENT",
        "client_contact": "NONE",
        "seed_sha256": sha256_file(seed_path),
        "taxonomy_sha256": sha256_file(taxonomy_path),
        "source_registry": cpi.SOURCE_REGISTRY,
        "weights": cpi.WEIGHTS,
        "thresholds": cpi.THRESHOLDS,
        "subscore_max": cpi.SUBSCORE_MAX,
        "freshness_window_days": cpi.FRESHNESS_WINDOW_DAYS,
        "freshness_floor": cpi.FRESHNESS_FLOOR,
        "summary": {
            "seed_signals": len(signals),
            "scored_opportunities": len(rows),
            "classification_counts": dict(sorted(Counter(r["classification"] for r in rows).items())),
            "confidence_counts": dict(sorted(Counter(r["confidence"]["confidence"] for r in rows).items())),
            "rows_with_contact_permission": 0,
        },
        "rows": rows,
    }
    return digest, rows, trace


def render_markdown(digest: dict) -> str:
    s = digest["summary"]
    lines = [
        "# Corporate Pain Index — local digest (CPI-v0.1)",
        "",
        f"- Mode: `{digest['mode']}`",
        "- Status: **internal proposed index, not globally validated**",
        "- Live connector: **NOT PRESENT**; outreach: **NOT SENT**",
        f"- Verification: {digest['verification_policy']}",
        f"- Receipts: {digest['receipt_note']}",
        f"- Trends: {digest['trends_policy']}",
        f"- Gate: {digest['gate_policy']}",
        "",
        "## Summary",
        "",
        f"- Seed signals: {s['seed_signals']}",
        f"- Scored opportunities: {s['scored_opportunities']}",
        "- Classifications: " + " · ".join(f"{k} {v}" for k, v in s["classification_counts"].items()),
        "- Confidence: " + " · ".join(f"{k} {v}" for k, v in s["confidence_counts"].items()),
        "- Rows with contact permission: 0",
        "",
        "## Rows (ordered by CPI desc, then entity/problem)",
        "",
        "| entity | problem | solution | CPI | pain /45 | impact /30 | readiness /25 | confidence | classification | no_contact |",
        "|---|---|---|---:|---:|---:|---:|---|---|---|",
    ]
    for row in digest["rows"]:
        lines.append(
            "| "
            + " | ".join(
                cell(value)
                for value in (
                    row["entity_id"],
                    row["problem_id"],
                    row["solution_id"],
                    row["cpi"],
                    row["pain_score"],
                    row["business_impact_score"],
                    row["readiness_score"],
                    row["confidence"]["confidence"],
                    row["classification"],
                    str(row["no_contact"]).lower(),
                )
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "A score is not permission. Every row stays UNVERIFIED with "
            "`contact_authorization=NOT_GRANTED`; only an explicit owner decision "
            "after human review may open a conversation.",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=Path, default=DEFAULT_SEED)
    parser.add_argument("--taxonomy", type=Path, default=DEFAULT_TAXONOMY)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    try:
        digest, rows, trace = build(args.seed, args.taxonomy)
    except (OSError, TypeError, ValueError) as exc:
        print(f"CPI INPUT ERROR: {exc}", file=sys.stderr)
        return 2

    out: Path = args.out_dir
    try:
        write_lf(out / "radar_v6_digest.json", pretty_json(digest))
        write_lf(out / "radar_v6_digest.md", render_markdown(digest))
        write_lf(out / "opportunities_v6.jsonl", "".join(compact_json(r) for r in rows))
        write_lf(out / "scoring_trace.json", pretty_json(trace))
        for name in (
            "radar_v6_digest.json",
            "radar_v6_digest.md",
            "opportunities_v6.jsonl",
            "scoring_trace.json",
        ):
            print(name, sha256_file(out / name))
    except OSError as exc:
        print(f"CPI OUTPUT ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
