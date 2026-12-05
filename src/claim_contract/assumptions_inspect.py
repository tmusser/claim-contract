"""Read-only inspection and binding checks for the v1 assumptions ledger sidecar.

Statuses are author/reviewer lifecycle declarations, never verified scientific facts.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from .binding import (
    build_contract_binding,
    build_profile_manifest_binding,
    contract_binding_from_dict,
    profile_manifest_binding_from_dict,
)
from .io import load_contract
from .metadata import TOOL_NAME, TOOL_VERSION
from .profile_diff import load_profile_manifest
from .profiles import get_profile_manifest

ASSUMPTION_STATUSES = ("OPEN", "REVIEWED", "CHALLENGED", "RETIRED")
ASSUMPTION_CATEGORIES = (
    "identifying", "measurement", "sampling", "model", "operational", "interpretive",
)
ASSUMPTIONS_INSPECTION_TYPE = "claim_contract.assumptions_inspection"
ASSUMPTIONS_SCOPE_NOTICE = (
    "Read-only recorded assumption states and exact contract/profile identity checks. "
    "A MATCH does not prove any assumption true, inspect its evidence, change a "
    "claim-contract verdict, or scientifically validate a claim."
)
_ID = re.compile(r"^[a-z][a-z0-9_]*$")
_REQUIRED_ROOT = {
    "schema_version", "type", "scope_notice", "scientific_validation",
    "automatic_adjudication", "mutates_contract", "contract",
    "claim_text", "assumptions",
}
_REQUIRED_CARD = {
    "id", "aliases", "category", "role", "statement", "scope", "status",
    "evidence", "caveat", "invalidation_trigger", "provenance",
    "review", "challenge", "retirement", "supersedes",
}
_REQUIRED_EVIDENCE = {"refs", "validation_method", "last_checked_at", "note"}
_REQUIRED_PROVENANCE = {"recorded_at", "source_refs"}
_REQUIRED_REVIEW = {"reviewed_at", "reviewed_by", "evidence_refs", "note"}
_REQUIRED_CHALLENGE = {"challenged_at", "challenged_by", "evidence_refs", "reason"}
_REQUIRED_RETIREMENT = {"retired_at", "retired_by", "reason"}


class _UniqueSafeLoader(yaml.SafeLoader):
    """Fail closed on duplicate keys instead of silently discarding a card field."""


def _construct_unique_mapping(loader: _UniqueSafeLoader, node: yaml.MappingNode) -> dict:
    loader.flatten_mapping(node)
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        if not isinstance(key, str):
            raise ValueError("Assumptions ledger keys must be strings.")
        if key in result:
            raise ValueError(f"Duplicate assumptions ledger key: {key}")
        result[key] = loader.construct_object(value_node)
    return result


_UniqueSafeLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_unique_mapping,
)


def _nonblank(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _required_map(value: object, fields: set[str], where: str) -> dict:
    if not isinstance(value, dict) or set(value) != fields:
        actual = set(value) if isinstance(value, dict) else set()
        raise ValueError(
            f"{where}: expected exact fields; missing={sorted(fields - actual)}, "
            f"extra={sorted(actual - fields)}"
        )
    return value


def _string_list(value: object, where: str, *, required: bool = False) -> None:
    if (
        not isinstance(value, list)
        or (required and not value)
        or any(not _nonblank(item) for item in value)
        or len(set(value)) != len(value)
    ):
        raise ValueError(f"{where}: expected unique nonblank strings.")


def _timestamp(value: object, where: str) -> None:
    if not _nonblank(value):
        raise ValueError(f"{where}: expected nonblank RFC3339 date-time.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("timezone is required")
    except ValueError as exc:
        raise ValueError(f"{where}: invalid offset-aware date-time.") from exc


def _nullable_text(value: object, where: str) -> None:
    if value is not None and not _nonblank(value):
        raise ValueError(f"{where}: expected nonblank text or null.")


def _validate_event(value: object, fields: set[str], where: str) -> None:
    record = _required_map(value, fields, where)
    time_key = {
        "review": "reviewed_at",
        "challenge": "challenged_at",
        "retirement": "retired_at",
    }[where.split(".")[-1]]
    _timestamp(record[time_key], f"{where}.{time_key}")
    for field in fields - {time_key, "evidence_refs"}:
        if not _nonblank(record[field]):
            raise ValueError(f"{where}.{field}: expected nonblank text.")
    if "evidence_refs" in fields:
        _string_list(record["evidence_refs"], f"{where}.evidence_refs")


def _validate_card(card: object, index: int, ids: set[str]) -> dict:
    where = f"assumptions[{index}]"
    item = _required_map(card, _REQUIRED_CARD, where)
    ident = item["id"]
    if not isinstance(ident, str) or not _ID.fullmatch(ident) or ident in ids:
        raise ValueError(f"{where}.id: malformed or duplicate assumption ID {ident!r}.")
    ids.add(ident)
    _string_list(item["aliases"], f"{where}.aliases")
    if item["category"] not in ASSUMPTION_CATEGORIES:
        raise ValueError(f"{where}.category: unsupported category.")
    for field in ("role", "statement", "scope", "invalidation_trigger"):
        if not _nonblank(item[field]):
            raise ValueError(f"{where}.{field}: expected nonblank text.")
    if item["status"] not in ASSUMPTION_STATUSES:
        raise ValueError(f"{where}.status: unsupported lifecycle state.")
    _nullable_text(item["caveat"], f"{where}.caveat")
    supersedes = item["supersedes"]
    if supersedes is not None and (
        not isinstance(supersedes, str) or not _ID.fullmatch(supersedes)
    ):
        raise ValueError(f"{where}.supersedes: malformed ID.")

    evidence = _required_map(item["evidence"], _REQUIRED_EVIDENCE, f"{where}.evidence")
    _string_list(evidence["refs"], f"{where}.evidence.refs")
    _nullable_text(evidence["validation_method"], f"{where}.evidence.validation_method")
    _nullable_text(evidence["note"], f"{where}.evidence.note")
    if evidence["last_checked_at"] is not None:
        _timestamp(evidence["last_checked_at"], f"{where}.evidence.last_checked_at")

    provenance = _required_map(
        item["provenance"], _REQUIRED_PROVENANCE, f"{where}.provenance"
    )
    _timestamp(provenance["recorded_at"], f"{where}.provenance.recorded_at")
    _string_list(provenance["source_refs"], f"{where}.provenance.source_refs", required=True)

    for event, fields in (
        ("review", _REQUIRED_REVIEW),
        ("challenge", _REQUIRED_CHALLENGE),
        ("retirement", _REQUIRED_RETIREMENT),
    ):
        if item[event] is not None:
            _validate_event(item[event], fields, f"{where}.{event}")

    status = item["status"]
    if status == "OPEN" and any(
        item[event] is not None for event in ("review", "challenge", "retirement")
    ):
        raise ValueError(f"{where}: OPEN cannot have lifecycle event records.")
    if status == "REVIEWED" and (
        item["review"] is None or item["challenge"] is not None
        or item["retirement"] is not None
    ):
        raise ValueError(f"{where}: REVIEWED requires only a review record.")
    if status == "CHALLENGED" and (
        item["review"] is None or item["challenge"] is None
        or item["retirement"] is not None
    ):
        raise ValueError(f"{where}: CHALLENGED requires review and challenge records.")
    if status == "RETIRED" and item["retirement"] is None:
        raise ValueError(f"{where}: RETIRED requires a retirement record.")
    return item


def _read_ledger(path: Path) -> dict:
    if path.suffix.lower() not in (".yaml", ".yml", ".json"):
        raise ValueError("Assumptions ledger must be YAML or JSON.")
    if path.suffix.lower() == ".json":
        def unique_pairs(pairs: list[tuple[str, Any]]) -> dict:
            output = {}
            for key, value in pairs:
                if key in output:
                    raise ValueError(f"Duplicate assumptions ledger key: {key}")
                output[key] = value
            return output

        def reject_constant(value: str) -> None:
            raise ValueError(f"Invalid JSON numeric constant: {value}")

        data = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=unique_pairs, parse_constant=reject_constant,
        )
    else:
        data = yaml.load(path.read_text(encoding="utf-8"), Loader=_UniqueSafeLoader)
    ledger = _required_map(data, _REQUIRED_ROOT, "assumptions ledger")
    if ledger["schema_version"] != "1.0" or ledger["type"] != "claim_contract.assumptions_ledger":
        raise ValueError("Unsupported assumptions-ledger schema version or type.")
    if not _nonblank(ledger["scope_notice"]) or "not scientific validation" not in ledger["scope_notice"]:
        raise ValueError("Assumptions ledger must preserve its non-scientific scope notice.")
    for key in ("scientific_validation", "automatic_adjudication", "mutates_contract"):
        if ledger[key] is not False:
            raise ValueError(f"Assumptions ledger {key} must be false.")
    if not _nonblank(ledger["claim_text"]):
        raise ValueError("Assumptions ledger claim_text must be nonblank.")
    contract = _required_map(
        ledger["contract"],
        {"version", "profile", "input_binding", "profile_manifest_binding"},
        "ledger.contract",
    )
    if not _nonblank(contract["version"]) or not _nonblank(contract["profile"]):
        raise ValueError("Ledger contract version and profile must be nonblank.")
    if not isinstance(contract["input_binding"], dict) or not isinstance(
        contract["profile_manifest_binding"], dict
    ):
        raise ValueError("Ledger binding values must be objects.")
    # Existing binding parsers enforce algorithms, canonicalization and
    # exact digest format, including rejecting unexpected binding fields below.
    for field in ("input_binding", "profile_manifest_binding"):
        binding = contract[field]
        if set(binding) != (
            {"algorithm", "canonicalization", "contract_sha256"} if field == "input_binding"
            else {"algorithm", "canonicalization", "profile_manifest_sha256"}
        ):
            raise ValueError(f"ledger.contract.{field} contains unknown/missing fields.")
    contract_binding_from_dict(contract["input_binding"])
    profile_manifest_binding_from_dict(contract["profile_manifest_binding"])
    assumptions = ledger["assumptions"]
    if not isinstance(assumptions, list) or not assumptions:
        raise ValueError("Assumptions ledger must contain at least one assumption.")
    ids: set[str] = set()
    for index, card in enumerate(assumptions):
        _validate_card(card, index, ids)
    return ledger


def _field(saved: object, actual: object) -> dict:
    match = saved == actual
    return {
        "status": "MATCH" if match else "MISMATCH",
        "saved": saved,
        "current": actual,
    }


def inspect_assumptions(
    ledger_path: Path,
    contract_path: Path,
    *,
    profile_manifest_path: Path | None = None,
    status: str | None = None,
    assumption_id: str | None = None,
    include_cards: bool = True,
) -> dict:
    """Inspect recorded card states and compare exact contract/profile bindings."""
    if status is not None and status not in ASSUMPTION_STATUSES:
        raise ValueError(f"Unsupported assumptions status: {status!r}.")
    ledger = _read_ledger(ledger_path)
    contract = load_contract(contract_path)
    declared = ledger["contract"]

    actual_profile = contract.get("profile")
    actual_version = contract.get("version")
    actual_claim = contract.get("claim")
    actual_claim_text = actual_claim.get("text") if isinstance(actual_claim, dict) else None
    if not _nonblank(actual_profile):
        raise ValueError("Supplied contract.profile is absent or invalid.")
    if not _nonblank(actual_version):
        raise ValueError("Supplied contract.version is absent or invalid.")
    if not _nonblank(actual_claim_text):
        raise ValueError("Supplied contract.claim.text is absent or invalid.")

    manifest = (
        load_profile_manifest(profile_manifest_path)
        if profile_manifest_path is not None
        else get_profile_manifest(actual_profile).to_dict()
    )
    manifest_profile = manifest.get("profile")
    manifest_name = manifest_profile.get("name") if isinstance(manifest_profile, dict) else None
    if not _nonblank(manifest_name):
        raise ValueError("Profile manifest is missing profile.name.")

    saved_contract = contract_binding_from_dict(declared["input_binding"])
    current_contract = build_contract_binding(contract)
    saved_profile = profile_manifest_binding_from_dict(declared["profile_manifest_binding"])
    current_profile = build_profile_manifest_binding(manifest)
    bindings = {
        "contract_sha256": _field(
            saved_contract.contract_sha256, current_contract.contract_sha256,
        ),
        "profile_manifest_sha256": _field(
            saved_profile.profile_manifest_sha256, current_profile.profile_manifest_sha256,
        ),
        "contract_version": _field(declared["version"], actual_version),
        "contract_profile": _field(declared["profile"], actual_profile),
        "manifest_profile": _field(declared["profile"], manifest_name),
        "claim_text": _field(ledger["claim_text"], actual_claim_text),
    }
    mismatches = [
        name for name, check in bindings.items() if check["status"] == "MISMATCH"
    ]
    counts = Counter(card["status"] for card in ledger["assumptions"])
    if assumption_id is not None:
        chosen = [card for card in ledger["assumptions"] if card["id"] == assumption_id]
        if not chosen:
            raise ValueError(f"Unknown assumption ID: {assumption_id!r}.")
    else:
        chosen = ledger["assumptions"]
    if status is not None:
        chosen = [card for card in chosen if card["status"] == status]

    return {
        "schema_version": "1.0",
        "type": ASSUMPTIONS_INSPECTION_TYPE,
        "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
        "scope_notice": ASSUMPTIONS_SCOPE_NOTICE,
        "scientific_validation": False,
        "automatic_adjudication": False,
        "mutates_contract": False,
        "changes_validation_verdict": False,
        "binding": {
            "status": "MATCH" if not mismatches else "MISMATCH",
            "profile_source": "supplied" if profile_manifest_path else "installed",
            "checks": bindings,
            "mismatches": mismatches,
        },
        "counts": {
            "total": len(ledger["assumptions"]),
            "selected": len(chosen),
            "by_status": {name: counts[name] for name in ASSUMPTION_STATUSES},
        },
        "filters": {"status": status, "id": assumption_id},
        # Return only selected recorded cards, without synthesizing evidence or
        # inferring truth from status. Verify mode may suppress them.
        "assumptions": chosen if include_cards else [],
    }


def format_assumptions_inspection(result: dict) -> str:
    lines = [
        ASSUMPTIONS_SCOPE_NOTICE,
        f"Binding: {result['binding']['status']}",
    ]
    for name, check in result["binding"]["checks"].items():
        lines.append(f"  {name}: {check['status']}")
        if check["status"] == "MISMATCH":
            lines.append(f"    saved: {check['saved']}")
            lines.append(f"    current: {check['current']}")
    lines += [
        f"Assumptions: {result['counts']['total']} total, {result['counts']['selected']} selected",
    ]
    for status, count in result["counts"]["by_status"].items():
        lines.append(f"  {status}: {count}")
    for card in result["assumptions"]:
        lines.append(
            f"{card['id']} [{card['status']}, {card['category']}] "
            f"{card['statement']}"
        )
        lines.append(f"  role: {card['role']}")
        lines.append(f"  scope: {card['scope']}")
        lines.append(f"  invalidation_trigger: {card['invalidation_trigger']}")
        if card["challenge"] is not None:
            lines.append(f"  challenge: {card['challenge']['reason']}")
    return "\n".join(lines)
