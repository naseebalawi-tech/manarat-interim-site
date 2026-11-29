#!/usr/bin/env python3
"""Local unittest suite for CPI-v0.1. No network, send, publish or git write."""
from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import cpi

HERE = Path(__file__).resolve().parent
TAXONOMY_PATH = HERE / "problem_taxonomy.json"
SEED_PATH = HERE / "signals_v6_seed.json"
BUILD = HERE / "build_v6.py"
OUTPUT_NAMES = (
    "radar_v6_digest.json",
    "radar_v6_digest.md",
    "opportunities_v6.jsonl",
    "scoring_trace.json",
)


def make_signal(**overrides: object) -> dict:
    row = {
        "signal_id": "test-001",
        "entity_id": "synth-test-co",
        "problem_id": "AFTER_HOURS_ENQUIRY",
        "source_id": "play",
        "url": "https://reviews.synthetic.invalid/play/test-co",
        "fetched_at": "2026-11-27T00:00:00Z",
        "content_sha256": "a" * 64,
        "signal_type": "complaint",
        "raw_value": 10,
        "age_days": 1,
        "reliability": 0.9,
    }
    row.update(overrides)
    return row


def seed_groups() -> dict[tuple[str, str], list[dict]]:
    signals = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    groups: dict[tuple[str, str], list[dict]] = {}
    for signal in signals:
        groups.setdefault((signal["entity_id"], signal["problem_id"]), []).append(signal)
    return groups


class CpiModuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.taxonomy = cpi.load_taxonomy(TAXONOMY_PATH)
        cls.groups = seed_groups()
        cls.rows = {
            key: cpi.score_cpi(group, cls.taxonomy)
            for key, group in cls.groups.items()
        }

    def test_weights_and_subscore_maxima_sum_to_100(self) -> None:
        self.assertEqual(sum(cpi.WEIGHTS.values()), 100.0)
        self.assertEqual(cpi.SUBSCORE_MAX, {"pain_score": 45.0, "business_impact_score": 30.0, "readiness_score": 25.0})
        self.assertEqual(set(cpi.WEIGHTS), set(cpi.COMPONENTS))

    def test_score_is_identical_when_signals_are_reordered(self) -> None:
        group = self.groups[("synth-example-co", "AFTER_HOURS_ENQUIRY")]
        forward = cpi.score_cpi(group, self.taxonomy)
        reverse = cpi.score_cpi(list(reversed(group)), self.taxonomy)
        self.assertEqual(forward, reverse)

    def test_confidence_rules_are_enforced(self) -> None:
        strong = make_signal()
        weak = make_signal(signal_id="test-002", source_id="trends", signal_type="trend_delta", raw_value=50, url="https://trends.synthetic.invalid/a")
        old_strong = make_signal(age_days=100)
        self.assertEqual(cpi.assess_confidence([strong])["confidence"], "medium")
        self.assertEqual(cpi.assess_confidence([strong, weak])["confidence"], "high")
        self.assertEqual(cpi.assess_confidence([strong, old_strong])["confidence"], "medium")
        self.assertEqual(cpi.assess_confidence([weak])["confidence"], "low")

    def test_freshness_floor_and_decay(self) -> None:
        self.assertEqual(cpi.freshness(1000), 0.2)
        self.assertLess(cpi.freshness(45), cpi.freshness(1))
        old = make_signal(age_days=1000, raw_value=20, reliability=0.5)
        self.assertEqual(cpi.adjusted_value(old), 0.1)

    def test_invalid_reliability_is_rejected(self) -> None:
        for value in (-0.1, 1.1, True, "0.9"):
            with self.assertRaises(cpi.SignalValidationError):
                cpi.validate_signals([make_signal(reliability=value)], self.taxonomy)

    def test_bare_domain_is_rejected_as_signal_url(self) -> None:
        with self.assertRaises(cpi.SignalValidationError) as ctx:
            cpi.validate_signals([make_signal(url="https://example.com")], self.taxonomy)
        self.assertIn("bare domain is not proof", str(ctx.exception))

    def test_missing_receipt_fields_are_rejected(self) -> None:
        signal = make_signal()
        del signal["content_sha256"]
        with self.assertRaises(cpi.SignalValidationError) as ctx:
            cpi.validate_signals([signal], self.taxonomy)
        self.assertIn("content_sha256", str(ctx.exception))
        bad_date = make_signal(fetched_at="2026-11-27")
        with self.assertRaises(cpi.SignalValidationError):
            cpi.validate_signals([bad_date], self.taxonomy)

    def test_unknown_source_or_signal_type_is_rejected(self) -> None:
        with self.assertRaises(cpi.SignalValidationError):
            cpi.validate_signals([make_signal(source_id="mystery")], self.taxonomy)
        with self.assertRaises(cpi.SignalValidationError):
            cpi.validate_signals([make_signal(signal_type="vibes")], self.taxonomy)

    def test_unknown_problem_id_is_rejected(self) -> None:
        with self.assertRaises(cpi.SignalValidationError) as ctx:
            cpi.validate_signals([make_signal(problem_id="NOT_A_PROBLEM")], self.taxonomy)
        self.assertIn("unknown problem_id", str(ctx.exception))

    def test_source_type_compatibility_is_enforced(self) -> None:
        with self.assertRaises(cpi.SignalValidationError) as ctx:
            cpi.validate_signals(
                [make_signal(source_id="trends", signal_type="complaint", url="https://trends.synthetic.invalid/x")],
                self.taxonomy,
            )
        self.assertIn("cannot emit signal_type", str(ctx.exception))
        with self.assertRaises(cpi.SignalValidationError):
            cpi.validate_signals(
                [make_signal(source_id="play", signal_type="trend_delta")], self.taxonomy
            )

    def test_negative_numeric_values_are_rejected(self) -> None:
        with self.assertRaises(cpi.SignalValidationError):
            cpi.validate_signals([make_signal(raw_value=-1)], self.taxonomy)
        with self.assertRaises(cpi.SignalValidationError):
            cpi.validate_signals([make_signal(age_days=-1)], self.taxonomy)

    def test_non_finite_numbers_are_rejected(self) -> None:
        for value in (math.nan, math.inf, -math.inf):
            with self.assertRaises(cpi.SignalValidationError):
                cpi.validate_signals([make_signal(raw_value=value)], self.taxonomy)
            with self.assertRaises(cpi.SignalValidationError):
                cpi.validate_signals([make_signal(reliability=value)], self.taxonomy)

    def test_non_string_ids_and_urls_are_rejected(self) -> None:
        for overrides in (
            {"signal_id": 123},
            {"entity_id": 123},
            {"problem_id": []},
            {"source_id": 123},
            {"url": 123},
        ):
            with self.assertRaises(cpi.SignalValidationError, msg=str(overrides)):
                cpi.validate_signals([make_signal(**overrides)], self.taxonomy)

    def test_impossible_calendar_timestamp_is_rejected(self) -> None:
        with self.assertRaises(cpi.SignalValidationError) as ctx:
            cpi.validate_signals(
                [make_signal(fetched_at="2026-13-45T99:99:99Z")], self.taxonomy
            )
        self.assertIn("fetched_at", str(ctx.exception))

    def test_taxonomy_requires_resolvable_solution(self) -> None:
        broken = json.loads(json.dumps(self.taxonomy))
        broken["problems"]["AFTER_HOURS_ENQUIRY"]["solution_id"] = "missing_solution"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "taxonomy.json"
            path.write_text(json.dumps(broken), encoding="utf-8")
            with self.assertRaises(cpi.TaxonomyValidationError):
                cpi.load_taxonomy(path)

    def test_two_distinct_weak_sources_give_medium_confidence(self) -> None:
        weak_a = make_signal(source_id="trends", signal_type="trend_delta", raw_value=50, url="https://trends.synthetic.invalid/a")
        weak_b = make_signal(
            signal_id="test-002", source_id="gdelt", signal_type="trend_delta",
            raw_value=50, url="https://gdelt.synthetic.invalid/b",
        )
        self.assertEqual(cpi.assess_confidence([weak_a, weak_b])["confidence"], "medium")

    def test_component_uses_max_not_sum(self) -> None:
        strong = make_signal(signal_id="a", raw_value=10, reliability=0.9)
        weak = make_signal(signal_id="b", raw_value=10, reliability=0.5)
        row = cpi.score_cpi([strong, weak], self.taxonomy)
        strongest = cpi.adjusted_value(strong)
        self.assertEqual(row["component_scores"]["severity"], round(25.0 * strongest, 2))
        self.assertLess(
            row["component_scores"]["severity"],
            25.0 * (cpi.adjusted_value(strong) + cpi.adjusted_value(weak)),
        )

    def test_duplicate_signal_id_is_rejected(self) -> None:
        with self.assertRaises(cpi.SignalValidationError):
            cpi.validate_signals([make_signal(), make_signal()], self.taxonomy)

    def test_trends_never_counts_as_severity(self) -> None:
        row = cpi.score_cpi(
            [make_signal(source_id="trends", signal_type="trend_delta", raw_value=100, url="https://trends.synthetic.invalid/x")],
            self.taxonomy,
        )
        self.assertEqual(row["component_scores"]["severity"], 0.0)
        self.assertGreater(row["component_scores"]["complaint_frequency"], 0.0)

    def test_classification_boundaries(self) -> None:
        problem = {"saleable": True}
        self.assertEqual(cpi.classify(80.0, "high", problem), "HIGH_PRIORITY_REVIEW_ONLY")
        self.assertEqual(cpi.classify(80.0, "medium", problem), "MONITOR_VERIFY")
        self.assertEqual(cpi.classify(79.99, "high", problem), "QUALIFY_FURTHER")
        self.assertEqual(cpi.classify(60.0, "high", problem), "QUALIFY_FURTHER")
        self.assertEqual(cpi.classify(59.99, "high", problem), "MONITOR")
        self.assertEqual(cpi.classify(40.0, "high", problem), "MONITOR")
        self.assertEqual(cpi.classify(39.99, "high", problem), "LOW_PRIORITY")

    def test_high_score_low_confidence_is_downgraded(self) -> None:
        row = self.rows[("synth-downgrade-case", "AFTER_HOURS_ENQUIRY")]
        self.assertGreater(row["cpi"], 80.0)
        self.assertEqual(row["confidence"]["confidence"], "low")
        self.assertEqual(row["classification"], "MONITOR_VERIFY")

    def test_no_fit_for_non_saleable_problem(self) -> None:
        row = self.rows[("synth-hotel-deliverability", "DELIVERABILITY")]
        self.assertEqual(row["classification"], "NO_FIT")
        self.assertFalse(row["saleable"])
        self.assertTrue(row["exclusion_reason"])

    def test_score_can_never_grant_contact_or_verification(self) -> None:
        signal = make_signal(
            verification_status="VERIFIED",
            contact_authorization="GRANTED",
            no_contact=False,
            next_step="contact_now",
        )
        row = cpi.score_cpi([signal], self.taxonomy)
        self.assertTrue(row["no_contact"])
        self.assertEqual(row["contact_authorization"], "NOT_GRANTED")
        self.assertEqual(row["verification_status"], "UNVERIFIED")
        self.assertEqual(row["next_step"], "owner_review_only")

    def test_row_hash_is_stable_and_covers_evidence(self) -> None:
        row = self.rows[("synth-example-co", "AFTER_HOURS_ENQUIRY")]
        clone = json.loads(json.dumps(row))
        clone.pop("row_sha256")
        canonical = json.dumps(clone, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        self.assertEqual(row["row_sha256"], hashlib.sha256(canonical.encode("utf-8")).hexdigest())


class BuildV6CliTests(unittest.TestCase):
    def run_build(self, out: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(BUILD), "--seed", str(SEED_PATH), "--taxonomy", str(TAXONOMY_PATH), "--out-dir", str(out)],
            cwd=str(HERE),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )

    def test_cli_outputs_are_byte_identical_on_rerun(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "first"
            second = Path(tmp) / "second"
            run1 = self.run_build(first)
            run2 = self.run_build(second)
            self.assertEqual(run1.returncode, 0, run1.stderr)
            self.assertEqual(run2.returncode, 0, run2.stderr)
            self.assertEqual(run1.stdout, run2.stdout)
            self.assertEqual(len(run1.stdout.strip().splitlines()), len(OUTPUT_NAMES))
            for name in OUTPUT_NAMES:
                a = (first / name).read_bytes()
                b = (second / name).read_bytes()
                self.assertEqual(a, b, name)
                self.assertNotIn(b"\r\n", a, f"{name} must use LF line endings")
            digest = json.loads((first / "radar_v6_digest.json").read_text(encoding="utf-8"))
            self.assertEqual(digest["mode"], cpi.MODE)
            self.assertEqual(digest["summary"]["seed_signals"], 20)
            self.assertEqual(digest["summary"]["scored_opportunities"], 5)
            self.assertEqual(digest["summary"]["rows_with_contact_permission"], 0)
            self.assertEqual(digest["live_connector"], "NOT_PRESENT")
            self.assertEqual(digest["outreach"], "NOT_SENT")
            rows = [json.loads(line) for line in (first / "opportunities_v6.jsonl").read_text(encoding="utf-8").splitlines() if line]
            self.assertEqual(len(rows), 5)
            for row in rows:
                self.assertTrue(row["no_contact"])
                self.assertEqual(row["verification_status"], "UNVERIFIED")
                self.assertEqual(row["contact_authorization"], "NOT_GRANTED")
            jsonl_bytes = (first / "opportunities_v6.jsonl").read_bytes()
            self.assertEqual(len(jsonl_bytes.splitlines()), 5)

    def test_source_modules_contain_no_network_or_send_capability(self) -> None:
        forbidden = ("requests", "socket", "urllib.request", "http.client", "smtplib", "subprocess", "gh.exe")
        for name in ("cpi.py", "build_v6.py"):
            source = (HERE / name).read_text(encoding="utf-8")
            for token in forbidden:
                self.assertNotIn(token, source, f"{name} contains forbidden token {token}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
