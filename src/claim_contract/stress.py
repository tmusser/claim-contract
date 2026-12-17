"""Inspect one evidence omission at a time under the original profile."""

from typing import Any

from .models import Report
from .validator import validate_contract

FIELDS = (
    "estimate.baseline_value",
    "uncertainty",
    "sample_size",
    "provenance.source",
    "checks.metric_definition_locked",
    "checks.missingness_assessed",
    "checks.composition_stability_assessed",
    "checks.treatment_assignment_validated",
    "checks.identifying_assumptions_documented",
    "checks.multiple_comparisons_assessed",
    "multiplicity.adjustment",
    "multiplicity.rationale",
    "caveats",
)


def _omissions(contract: dict[str, Any]):
    evidence = contract.get("evidence")
    if not isinstance(evidence, dict):
        return
    for field in FIELDS:
        group, _, key = field.rpartition(".")
        parent = evidence.get(group) if group else evidence
        if not isinstance(parent, dict):
            continue
        value = parent.get(key)
        if value in (None, "", [], {}) or (group == "checks" and value is not True):
            continue
        # Copy only the edited path, including when YAML aliases share mappings.
        edited = parent.copy()
        del edited[key]
        variant = {**evidence, group: edited} if group else edited
        yield "evidence." + field, {**contract, "evidence": variant}


def _findings(report: Report) -> set[str]:
    return {f"{f.rule_id} @ {f.path}" for f in report.findings}


def stress(contract: dict[str, Any]) -> dict[str, Any]:
    original = validate_contract(contract)
    baseline = original.to_dict()
    before = _findings(original)
    cases = []
    for path, variant in _omissions(contract):
        result = validate_contract(variant)
        after = _findings(result)
        cases.append({
            "removed": path,
            "added_findings": sorted(after - before),
            "removed_findings": sorted(before - after),
            "report": result.to_dict(),
        })
    return {
        "type": "claim_contract.stress",
        "schema_version": "1.0",
        "tool": baseline["tool"],
        "scientific_validation": False,
        "scope_notice": "Only declared minimum-contract sensitivity is tested. "
                        "An unchanged verdict does not establish robustness.",
        "not_evaluated": baseline["not_evaluated"],
        "baseline": baseline,
        "cases": cases,
    }


def format_stress(result: dict[str, Any]) -> str:
    base = result["baseline"]
    lines = [
        f"Declared minimum contract ({base['profile']})  {base['verdict']}",
        base["claim_text"],
        *[f"  {f['severity']} {f['rule_id']} @ {f['path']}" for f in base["findings"]],
        "",
        "Remove one field at a time",
    ]
    for case in result["cases"]:
        lines.append(f"{case['report']['verdict']:6}  {case['removed']}")
        for sign, key in (("+", "added_findings"), ("-", "removed_findings")):
            lines.extend(f"        {sign} {item}" for item in case[key])
        if not case["added_findings"] and not case["removed_findings"]:
            lines.append("        No rule/path change")
    if not result["cases"]:
        lines.append("No eligible evidence fields.")
    return "\n".join([*lines, "", result["scope_notice"], base["scope_notice"]])
