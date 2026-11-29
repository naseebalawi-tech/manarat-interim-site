#!/usr/bin/env python3
"""Local unittest suite for the Global Opportunity Radar CLI.

Every test runs the CLI as a real subprocess. No network, no git, no writes
outside this radar folder except temporary files made by tempfile.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLI = HERE / "radar_cli.py"
SEED = HERE / "seed_opportunities.json"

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
PERMALINK = (
    "https://github.com/naseebalawi-tech/manarat-engineering/pull/121"
    "#issuecomment-7224305711"
)
RANK = {"high": 0, "medium": 1, "low": 2}


def run_cli(*args: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLI), *[str(a) for a in args]],
        cwd=str(HERE),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def make_row(row_id: str, entity: str, **overrides: object) -> dict:
    row = {
        "id": row_id,
        "entity": entity,
        "source_comment_id": "7224305711",
        "source_url": PERMALINK,
        "source_date": "2026-11-27T17:20:57Z",
        "need": "Local test need statement.",
        "eligibility": "Local test eligibility statement.",
        "priority": "low",
        "next_step": "Verify before any action; no send authorised.",
        "verification_status": "UNVERIFIED",
    }
    row.update(overrides)
    return row


def write_seed(folder: Path, rows: list[dict], name: str = "seed.json") -> Path:
    path = folder / name
    path.write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return path


class RadarCliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        result = run_cli("--seed", SEED, "--format", "json")
        if result.returncode != 0:
            raise AssertionError(f"CLI failed on shipped seed: {result.stderr}")
        cls.digest = json.loads(result.stdout)
        cls.rows = cls.digest["rows"]

    def test_shipped_seed_emits_all_mandatory_fields(self) -> None:
        self.assertEqual(len(self.rows), 16)
        for row in self.rows:
            for field in MANDATORY_FIELDS:
                self.assertIn(field, row, f"{row.get('id')} missing {field}")
                self.assertTrue(
                    isinstance(row[field], str) and row[field].strip(),
                    f"{row.get('id')} has empty {field}",
                )
            self.assertEqual(row["verification_status"], "UNVERIFIED")
        summary = self.digest["summary"]
        self.assertEqual(summary["seed_rows"], 19)
        self.assertEqual(summary["unique_rows"], 16)
        self.assertEqual(summary["duplicates_suppressed"], 3)
        self.assertEqual(summary["priority_counts"], {"high": 4, "medium": 4, "low": 8})

    def test_priority_order_and_id_tie_break(self) -> None:
        ids = [row["id"] for row in self.rows]
        rank_by_id = {r["id"]: RANK[r["priority"]] for r in self.rows}
        expected = sorted(ids, key=lambda i: (rank_by_id[i], i))
        self.assertEqual(ids, expected)
        ranks = [RANK[row["priority"]] for row in self.rows]
        self.assertEqual(ranks, sorted(ranks))
        self.assertEqual(ids[0], "organizer-creatorshq")
        self.assertEqual(ids[-1], "participant-publicis")
        self.assertEqual(self.digest["priority_order"]["order"], ["high", "medium", "low"])

    def test_dedupe_is_deterministic_under_row_reordering(self) -> None:
        seed_rows = json.loads(SEED.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            reversed_seed = write_seed(Path(tmp), list(reversed(seed_rows)), "reversed.json")
            result = run_cli("--seed", reversed_seed, "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
        other = json.loads(result.stdout)
        self.assertEqual(
            [r["id"] for r in other["rows"]], [r["id"] for r in self.rows]
        )
        self.assertEqual(
            [r["dedupe_key"] for r in other["rows"]],
            [r["dedupe_key"] for r in self.rows],
        )
        self.assertEqual(
            other["deduplication"]["suppressed_ids"],
            self.digest["deduplication"]["suppressed_ids"],
        )
        self.assertEqual(
            self.digest["deduplication"]["suppressed_ids"],
            [
                "organizer-simon-squibb-duplicate",
                "participant-bilibili-duplicate",
                "participant-publicis-duplicate",
            ],
        )

    def test_verified_status_is_always_forced_to_unverified(self) -> None:
        rows = [
            make_row("a-first", "Alpha Entity", verification_status="VERIFIED"),
            make_row("b-second", "Beta Entity", verification_status="verified"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = write_seed(Path(tmp), rows)
            result = run_cli("--seed", path, "--format", "json")
        self.assertEqual(result.returncode, 0, result.stderr)
        digest = json.loads(result.stdout)
        self.assertEqual(
            [r["verification_status"] for r in digest["rows"]],
            ["UNVERIFIED", "UNVERIFIED"],
        )

    def test_unknown_source_comment_is_rejected(self) -> None:
        rows = [make_row("bad-source", "Alpha Entity", source_comment_id="9999999999")]
        with tempfile.TemporaryDirectory() as tmp:
            path = write_seed(Path(tmp), rows)
            result = run_cli("--seed", path, "--format", "json")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("source_comment_id", result.stderr)

    def test_bare_domain_is_rejected_as_source_url(self) -> None:
        rows = [make_row("bare", "Alpha Entity", source_url="https://example.com")]
        with tempfile.TemporaryDirectory() as tmp:
            path = write_seed(Path(tmp), rows)
            result = run_cli("--seed", path, "--format", "json")
        self.assertEqual(result.returncode, 2)
        self.assertIn("bare domain is not proof", result.stderr)

    def test_markdown_digest_contains_rows_and_honesty_notice(self) -> None:
        result = run_cli("--seed", SEED, "--format", "markdown")
        self.assertEqual(result.returncode, 0, result.stderr)
        md = result.stdout
        self.assertIn("READY_LOCAL", md)
        self.assertIn("NOT READY", md)
        self.assertIn("bare domain", md.lower())
        self.assertIn("7224305711", md)
        for row in self.rows:
            self.assertIn(row["id"], md)
            self.assertIn(row["entity"], md)
        self.assertGreaterEqual(md.count("UNVERIFIED"), 16)

    def test_out_dir_writes_json_and_markdown_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "digest"
            result = run_cli("--seed", SEED, "--format", "both", "--out-dir", out)
            self.assertEqual(result.returncode, 0, result.stderr)
            json_path = out / "radar_digest.json"
            md_path = out / "radar_digest.md"
            self.assertTrue(json_path.is_file())
            self.assertTrue(md_path.is_file())
            written = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(len(written["rows"]), 16)
            self.assertTrue(
                md_path.read_text(encoding="utf-8").startswith("# Global Opportunity Radar")
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
