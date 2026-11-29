#!/usr/bin/env python3
"""CPI-v0.1 — offline, deterministic Corporate Pain Index scorer.

This module is a *pure* scoring layer for the Global Opportunity Radar. It:
  - performs no network access, no fetch, no send, and no GitHub write;
  - never changes verification_status away from UNVERIFIED;
  - never grants contact permission (no_contact is always True);
  - rejects bare domains and any signal without a receipt-shaped record.

Google Trends is treated only as a weak relative-attention signal mapped to
complaint_frequency. It is never used as a severity or financial-impact claim.
CPI-v0.1 is an internal proposed index, not a globally validated standard.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import math
import re
from pathlib import Path
from urllib.parse import urlsplit

CPI_VERSION = "CPI-v0.1"
MODE = "LOCAL_SYNTHETIC_SEED_ONLY"

COMPONENTS = (
    "severity",
    "complaint_frequency",
    "financial_operational_impact",
    "solution_fit",
    "budget_signals",
    "decisionmaker_access",
)
WEIGHTS = {
    "severity": 25.0,
    "complaint_frequency": 20.0,
    "financial_operational_impact": 20.0,
    "solution_fit": 15.0,
    "budget_signals": 10.0,
    "decisionmaker_access": 10.0,
}
SUBSCORES = {
    "pain_score": ("severity", "complaint_frequency"),
    "business_impact_score": ("financial_operational_impact", "budget_signals"),
    "readiness_score": ("solution_fit", "decisionmaker_access"),
}
SUBSCORE_MAX = {
    name: sum(WEIGHTS[component] for component in components)
    for name, components in SUBSCORES.items()
}

# Denominators for raw_value -> saturation. Sources that publish relative
# indices (Trends 0-100) are deliberately given a weak denominator and weight.
THRESHOLDS = {
    "complaint": 10.0,
    "review_low_rating": 10.0,
    "outage": 3.0,
    "status_incident": 3.0,
    "risk_factor": 3.0,
    "hiring": 2.0,
    "tender": 2.0,
    "trend_delta": 50.0,
    "news_mention": 5.0,
    "finance_context": 5.0,
    "capability_fit": 1.0,
    "decision_access": 1.0,
}

# Every signal type maps to exactly one CPI component. This prevents a weak
# Trends signal from ever being counted as problem severity.
SIGNAL_COMPONENT = {
    "complaint": "severity",
    "review_low_rating": "severity",
    "outage": "severity",
    "status_incident": "severity",
    "risk_factor": "financial_operational_impact",
    "finance_context": "financial_operational_impact",
    "hiring": "budget_signals",
    "tender": "budget_signals",
    "trend_delta": "complaint_frequency",
    "news_mention": "complaint_frequency",
    "capability_fit": "solution_fit",
    "decision_access": "decisionmaker_access",
}

SOURCE_REGISTRY = {
    "play": {"label": "Google Play reviews", "class": "strong"},
    "g2": {"label": "G2 reviews", "class": "strong"},
    "trustpilot": {"label": "Trustpilot reviews", "class": "strong"},
    "edgar": {"label": "SEC EDGAR risk factors", "class": "strong"},
    "status_page": {"label": "Official status/incident page", "class": "strong"},
    "jobs": {"label": "Public job postings", "class": "strong"},
    "tender": {"label": "Public tender notices", "class": "strong"},
    "news_rss": {"label": "Google News RSS / alert-like trigger", "class": "weak"},
    "gdelt": {"label": "GDELT event volume", "class": "weak"},
    "trends": {"label": "Google Trends relative interest", "class": "weak"},
    "similarweb": {"label": "Similarweb traffic context", "class": "weak"},
    "finance": {"label": "Google Finance context", "class": "weak"},
    "manual_review": {"label": "Internal manual review note", "class": "weak"},
}

# A source may only emit the signal types it is actually able to observe. This
# is what makes "Trends is never severity" an enforced invariant, not a comment.
SOURCE_SIGNAL_TYPES = {
    "play": frozenset({"complaint", "review_low_rating"}),
    "g2": frozenset({"complaint", "review_low_rating"}),
    "trustpilot": frozenset({"complaint", "review_low_rating"}),
    "edgar": frozenset({"risk_factor"}),
    "status_page": frozenset({"outage", "status_incident"}),
    "jobs": frozenset({"hiring"}),
    "tender": frozenset({"tender"}),
    "news_rss": frozenset({"trend_delta", "news_mention"}),
    "gdelt": frozenset({"trend_delta", "news_mention"}),
    "trends": frozenset({"trend_delta"}),
    "similarweb": frozenset({"trend_delta"}),
    "finance": frozenset({"finance_context"}),
    "manual_review": frozenset(THRESHOLDS),
}

FRESHNESS_WINDOW_DAYS = 45.0
FRESHNESS_FLOOR = 0.2
HIGH_CONFIDENCE_MIN_DISTINCT_SOURCES = 2
HIGH_CPI_THRESHOLD = 80.0
QUALIFY_CPI_THRESHOLD = 60.0
MONITOR_CPI_THRESHOLD = 40.0

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
ISO_Z_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
SIGNAL_FIELDS = (
    "signal_id",
    "entity_id",
    "problem_id",
    "source_id",
    "url",
    "fetched_at",
    "content_sha256",
    "signal_type",
    "raw_value",
    "age_days",
    "reliability",
)


class SignalValidationError(ValueError):
    """Raised when a signal violates the offline evidence contract."""


class TaxonomyValidationError(ValueError):
    """Raised when problem_taxonomy.json is malformed."""


def is_bare_domain(url: str) -> bool:
    """True when an http(s) URL has no path; bare domains are not proof."""
    parts = urlsplit(url.strip())
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        return True
    return parts.path.strip("/") == ""


def _is_nonempty_string(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_finite_number(value: object) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value)
    except (OverflowError, TypeError):
        return False


def _is_valid_iso_z(value: object) -> bool:
    if not isinstance(value, str) or not ISO_Z_RE.match(value):
        return False
    try:
        parsed = datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return False
    return parsed.strftime("%Y-%m-%dT%H:%M:%SZ") == value


def load_taxonomy(path: Path) -> dict:
    try:
        data = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise TaxonomyValidationError(f"cannot read taxonomy {path}: {exc}") from exc
    try:
        taxonomy = json.loads(data)
    except json.JSONDecodeError as exc:
        raise TaxonomyValidationError(f"invalid JSON in {path}: {exc}") from exc
    if taxonomy.get("cpi_version") != CPI_VERSION:
        raise TaxonomyValidationError(f"taxonomy cpi_version must be {CPI_VERSION}")
    problems = taxonomy.get("problems")
    if not isinstance(problems, dict) or not problems:
        raise TaxonomyValidationError("taxonomy.problems must be a non-empty object")
    solutions = taxonomy.get("solutions")
    if not isinstance(solutions, dict) or not solutions:
        raise TaxonomyValidationError("taxonomy.solutions must be a non-empty object")
    for problem_id, entry in problems.items():
        if not isinstance(entry, dict):
            raise TaxonomyValidationError(f"problem {problem_id} must be an object")
        solution_id = entry.get("solution_id")
        if not isinstance(solution_id, str) or not solution_id:
            raise TaxonomyValidationError(f"problem {problem_id} has no solution_id")
        if solution_id not in solutions:
            raise TaxonomyValidationError(
                f"problem {problem_id} references unknown solution_id '{solution_id}'"
            )
        if not isinstance(entry.get("saleable"), bool):
            raise TaxonomyValidationError(f"problem {problem_id} has no boolean saleable")
        if not entry["saleable"] and not str(entry.get("exclusion_reason", "")).strip():
            raise TaxonomyValidationError(
                f"non-saleable problem {problem_id} requires an exclusion_reason"
            )
    return taxonomy


def validate_signals(signals: list, taxonomy: dict) -> None:
    """Validate every signal; collect all errors before raising."""
    errors: list[str] = []
    if not isinstance(signals, list) or not signals:
        raise SignalValidationError("signals must be a non-empty JSON array")
    seen: set[str] = set()
    problems = taxonomy["problems"]
    string_fields = (
        "signal_id", "entity_id", "problem_id", "source_id", "url",
        "fetched_at", "content_sha256", "signal_type",
    )
    for index, signal in enumerate(signals):
        label = f"signal[{index}]"
        if not isinstance(signal, dict):
            errors.append(f"{label}: must be a JSON object")
            continue
        for field in SIGNAL_FIELDS:
            value = signal.get(field)
            if value is None or (isinstance(value, str) and not value.strip()):
                errors.append(f"{label}: missing or empty field '{field}'")
        for field in string_fields:
            value = signal.get(field)
            if value is not None and not _is_nonempty_string(value):
                errors.append(f"{label}: '{field}' must be a non-empty string")
        signal_id = signal.get("signal_id")
        if _is_nonempty_string(signal_id):
            if signal_id in seen:
                errors.append(f"{label}: duplicate signal_id '{signal_id}'")
            seen.add(signal_id)
        problem_id = signal.get("problem_id")
        if isinstance(problem_id, str) and problem_id not in problems:
            errors.append(f"{label}: unknown problem_id '{problem_id}'")
        source_id = signal.get("source_id")
        if isinstance(source_id, str) and source_id not in SOURCE_REGISTRY:
            errors.append(f"{label}: unknown source_id '{source_id}'")
        signal_type = signal.get("signal_type")
        if isinstance(signal_type, str):
            if signal_type not in THRESHOLDS:
                errors.append(f"{label}: unknown signal_type '{signal_type}'")
            elif SIGNAL_COMPONENT[signal_type] not in COMPONENTS:
                errors.append(f"{label}: unmapped signal_type '{signal_type}'")
            if isinstance(source_id, str) and source_id in SOURCE_REGISTRY:
                if signal_type not in SOURCE_SIGNAL_TYPES[source_id]:
                    errors.append(
                        f"{label}: source_id '{source_id}' cannot emit signal_type "
                        f"'{signal_type}'; source/type compatibility is enforced"
                    )
        url = signal.get("url")
        if isinstance(url, str) and is_bare_domain(url):
            errors.append(f"{label}: bare domain is not proof: '{url}'")
        if not _is_valid_iso_z(signal.get("fetched_at")):
            errors.append(
                f"{label}: fetched_at must be a real ISO-8601 UTC timestamp, "
                "e.g. 2026-11-29T00:00:00Z"
            )
        digest = signal.get("content_sha256")
        if not isinstance(digest, str) or not SHA256_RE.match(digest):
            errors.append(f"{label}: content_sha256 must be 64 lowercase hex characters")
        raw_value = signal.get("raw_value")
        if not _is_finite_number(raw_value) or raw_value < 0:
            errors.append(f"{label}: raw_value must be a finite non-negative number")
        age_days = signal.get("age_days")
        if (not isinstance(age_days, int) or isinstance(age_days, bool) or age_days < 0):
            errors.append(f"{label}: age_days must be a non-negative integer")
        reliability = signal.get("reliability")
        if not _is_finite_number(reliability) or not 0.0 <= float(reliability) <= 1.0:
            errors.append(f"{label}: reliability must be a finite number between 0 and 1")
    if errors:
        raise SignalValidationError("; ".join(errors))


def freshness(age_days: int) -> float:
    """Exponential decay with a hard 0.2 floor."""
    return max(FRESHNESS_FLOOR, math.exp(-float(age_days) / FRESHNESS_WINDOW_DAYS))


def adjusted_value(signal: dict) -> float:
    """v * freshness * reliability, rounded to six decimals."""
    saturation = min(1.0, float(signal["raw_value"]) / THRESHOLDS[signal["signal_type"]])
    return round(saturation * freshness(signal["age_days"]) * float(signal["reliability"]), 6)


def assess_confidence(signals: list) -> dict:
    distinct = sorted({signal["source_id"] for signal in signals})
    strong_present = any(SOURCE_REGISTRY[s]["class"] == "strong" for s in distinct)
    max_age = max(int(signal["age_days"]) for signal in signals)
    fresh = max_age <= FRESHNESS_WINDOW_DAYS
    if len(distinct) >= HIGH_CONFIDENCE_MIN_DISTINCT_SOURCES and strong_present and fresh:
        level = "high"
    elif strong_present or len(distinct) >= HIGH_CONFIDENCE_MIN_DISTINCT_SOURCES:
        level = "medium"
    else:
        level = "low"
    return {
        "confidence": level,
        "distinct_sources": len(distinct),
        "source_ids": distinct,
        "strong_source_present": strong_present,
        "max_signal_age_days": max_age,
        "fresh": fresh,
    }


def classify(cpi: float, confidence: str, problem: dict) -> str:
    """Deterministic bucket. A high score with low confidence is downgraded."""
    if not problem.get("saleable", False):
        return "NO_FIT"
    if cpi >= HIGH_CPI_THRESHOLD and confidence != "high":
        return "MONITOR_VERIFY"
    if cpi >= HIGH_CPI_THRESHOLD and confidence == "high":
        return "HIGH_PRIORITY_REVIEW_ONLY"
    if cpi >= QUALIFY_CPI_THRESHOLD:
        return "QUALIFY_FURTHER"
    if cpi >= MONITOR_CPI_THRESHOLD:
        return "MONITOR"
    return "LOW_PRIORITY"


def score_cpi(signals: list, taxonomy: dict) -> dict:
    """Score one (entity_id, problem_id) group. Pure; no I/O beyond validation."""
    validate_signals(signals, taxonomy)
    problem_ids = {signal["problem_id"] for signal in signals}
    if len(problem_ids) != 1:
        raise SignalValidationError("a scoring group must contain one problem_id")
    entity_ids = {signal["entity_id"] for signal in signals}
    if len(entity_ids) != 1:
        raise SignalValidationError("a scoring group must contain one entity_id")
    problem_id = next(iter(problem_ids))
    problem = taxonomy["problems"][problem_id]

    maxima: dict[str, float] = {}
    evidence = []
    for signal in sorted(signals, key=lambda item: item["signal_id"]):
        component = SIGNAL_COMPONENT[signal["signal_type"]]
        value = adjusted_value(signal)
        maxima[component] = max(maxima.get(component, 0.0), value)
        evidence.append(
            {
                "signal_id": signal["signal_id"],
                "source_id": signal["source_id"],
                "source_class": SOURCE_REGISTRY[signal["source_id"]]["class"],
                "url": signal["url"],
                "fetched_at": signal["fetched_at"],
                "content_sha256": signal["content_sha256"],
                "signal_type": signal["signal_type"],
                "component": component,
                "raw_value": signal["raw_value"],
                "age_days": signal["age_days"],
                "reliability": signal["reliability"],
                "adjusted_value": value,
            }
        )

    component_scores = {
        component: round(WEIGHTS[component] * maxima.get(component, 0.0), 2)
        for component in COMPONENTS
    }
    subscores = {
        name: round(sum(component_scores[c] for c in members), 2)
        for name, members in SUBSCORES.items()
    }
    cpi = round(sum(component_scores.values()), 2)
    confidence = assess_confidence(signals)
    classification = classify(cpi, confidence["confidence"], problem)
    solution = taxonomy.get("solutions", {}).get(problem["solution_id"], {})

    row = {
        "entity_id": next(iter(entity_ids)),
        "problem_id": problem_id,
        "solution_id": problem["solution_id"],
        "solution_label": solution.get("label_en", problem["solution_id"]),
        "saleable": problem.get("saleable", False),
        "cpi": cpi,
        "pain_score": subscores["pain_score"],
        "business_impact_score": subscores["business_impact_score"],
        "readiness_score": subscores["readiness_score"],
        "component_scores": component_scores,
        "confidence": confidence,
        "classification": classification,
        "exclusion_reason": problem.get("exclusion_reason", ""),
        "evidence_count": len(evidence),
        "evidence": evidence,
        "verification_status": "UNVERIFIED",
        "contact_authorization": "NOT_GRANTED",
        "no_contact": True,
        "next_step": "owner_review_only",
        "cpi_version": CPI_VERSION,
        "scoring_rule": "component = weight * max(adjusted signals); cpi = sum(components)",
    }
    canonical = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    row["row_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return row

