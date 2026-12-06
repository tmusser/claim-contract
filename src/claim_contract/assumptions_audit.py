"""Non-adjudicating lineage and lifecycle hygiene audit for assumptions ledgers."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from pathlib import Path

from .assumptions_inspect import inspect_assumptions
from .metadata import TOOL_NAME, TOOL_VERSION

AUDIT_TYPE = "claim_contract.assumptions_lifecycle_audit"
SCOPE_NOTICE = (
    "Read-only lifecycle chronology, local supersession graph, aliases, and "
    "contract/profile identity checks. Findings describe record hygiene, not "
    "assumption truth, evidence quality, or scientific validity."
)


def _time(value: str) -> datetime:
    # Input has already passed the v1 ledger reader's offset-aware date validation.
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _cycles(ancestors: dict[str, str]) -> list[tuple[str, ...]]:
    """Find each local cycle once; ignore edges to unprovided history."""
    found: set[tuple[str, ...]] = set()
    visited: set[str] = set()
    for origin in sorted(ancestors):
        if origin in visited:
            continue
        path: list[str] = []
        positions: dict[str, int] = {}
        current = origin
        while current in ancestors and current not in visited:
            if current in positions:
                cycle = path[positions[current]:]
                smallest = min(range(len(cycle)), key=lambda i: cycle[i])
                normalized = tuple(cycle[smallest:] + cycle[:smallest])
                found.add(normalized)
                break
            positions[current] = len(path)
            path.append(current)
            current = ancestors[current]
        visited.update(path)
    return sorted(found)


def audit_assumptions(
    ledger: Path,
    contract: Path,
    *,
    profile_manifest: Path | None = None,
    warnings_as_errors: bool = False,
) -> dict:
    """Audit recorded consistency only, leaving v1 ledger and verdict untouched."""
    inspection = inspect_assumptions(
        ledger, contract, profile_manifest_path=profile_manifest,
    )
    cards = inspection["assumptions"]
    by_id = {card["id"]: card for card in cards}
    findings: list[dict] = []

    def add(severity: str, code: str, ident: str, field: str, reason: str,
            related_id: str | None = None) -> None:
        findings.append({
            "severity": severity, "code": code, "assumption_id": ident,
            "field": field, "related_id": related_id, "reason": reason,
        })

    # The schema enforces unique primary IDs and proper per-card lifecycle
    # records; it cannot capture cross-card ambiguity or chronological order.
    aliases: dict[str, set[str]] = defaultdict(set)
    for card in cards:
        ident = card["id"]
        for alias in card["aliases"]:
            aliases[alias].add(ident)
            if alias in by_id and alias != ident:
                aliases[alias].add(alias)
        if ident in card["aliases"]:
            add("WARN", "SELF_ALIAS", ident, "aliases",
                "Alias duplicates this card's stable ID.")

    for alias, owners in sorted(aliases.items()):
        if len(owners) > 1:
            add("WARN", "AMBIGUOUS_ALIAS", min(owners), "aliases",
                f"Alias {alias!r} refers to multiple stable IDs: {', '.join(sorted(owners))}")

    predecessor_map: dict[str, str] = {}
    successors: dict[str, list[str]] = defaultdict(list)
    for card in cards:
        ident = card["id"]
        older = card["supersedes"]
        if older is not None:
            if older == ident:
                add("ERROR", "SELF_SUPERSESSION", ident, "supersedes",
                    "Assumption cannot supersede itself.", older)
            elif older not in by_id:
                add("INFO", "EXTERNAL_PREDECESSOR", ident, "supersedes",
                    "Predecessor is not in this ledger; inspect retained history manually.",
                    older)
            else:
                predecessor_map[ident] = older
                successors[older].append(ident)
                if _time(card["provenance"]["recorded_at"]) < _time(
                    by_id[older]["provenance"]["recorded_at"]
                ):
                    add("ERROR", "SUCCESSOR_PREDATES_PREDECESSOR", ident,
                        "provenance.recorded_at",
                        "Successor's recorded date precedes the local predecessor.",
                        older)
                if by_id[older]["status"] != "RETIRED":
                    add("WARN", "PREDECESSOR_NOT_RETIRED", ident, "supersedes",
                        "Local predecessor is not RETIRED; inspect the intended transition.",
                        older)

    for older, newer in sorted(successors.items()):
        if len(newer) > 1:
            add("WARN", "BRANCHED_SUPERSESSION", older, "supersedes",
                "Multiple local successors share this predecessor: "
                + ", ".join(sorted(newer)))

    for cycle in _cycles(predecessor_map):
        add("ERROR", "SUPERSESSION_CYCLE", cycle[0], "supersedes",
            "Local supersession cycle: " + " -> ".join((*cycle, cycle[0])))

    for card in cards:
        ident = card["id"]
        created = _time(card["provenance"]["recorded_at"])
        events = [
            ("review.reviewed_at", card["review"]["reviewed_at"])
            if card["review"] is not None else None,
            ("challenge.challenged_at", card["challenge"]["challenged_at"])
            if card["challenge"] is not None else None,
            ("retirement.retired_at", card["retirement"]["retired_at"])
            if card["retirement"] is not None else None,
        ]
        previous = ("provenance.recorded_at", created)
        for event in events:
            if event is None:
                continue
            key, timestamp = event
            current = _time(timestamp)
            if current < previous[1]:
                add("ERROR", "LIFECYCLE_TIME_ORDER", ident, key,
                    f"{key} precedes {previous[0]} in recorded lifecycle.")
            previous = (key, current)

    counts = {name: sum(item["severity"] == name for item in findings)
              for name in ("ERROR", "WARN", "INFO")}
    binding_match = inspection["binding"]["status"] == "MATCH"
    passed = (
        binding_match and counts["ERROR"] == 0
        and (counts["WARN"] == 0 or not warnings_as_errors)
    )
    return {
        "schema_version": "1.0",
        "type": AUDIT_TYPE,
        "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
        "scope_notice": SCOPE_NOTICE,
        "scientific_validation": False,
        "automatic_adjudication": False,
        "mutates_contract": False,
        "changes_validation_verdict": False,
        "warnings_as_errors": warnings_as_errors,
        "passed": passed,
        "binding": inspection["binding"],
        "counts": {
            "assumptions_checked": len(cards),
            "local_supersession_edges": len(predecessor_map),
            "findings": counts,
        },
        "findings": findings,
    }


def format_assumptions_audit(result: dict) -> str:
    lines = [
        SCOPE_NOTICE,
        f"Audit: {'PASS' if result['passed'] else 'FAIL'}",
        f"Binding: {result['binding']['status']}",
    ]
    for check in result["binding"]["mismatches"]:
        lines.append(f"  BINDING_MISMATCH: {check}")
    for severity, n in result["counts"]["findings"].items():
        lines.append(f"  {severity}: {n}")
    for item in result["findings"]:
        lines.append(
            f"{item['severity']} {item['code']} [{item['assumption_id']}]: "
            f"{item['reason']}"
        )
    return "\n".join(lines)
