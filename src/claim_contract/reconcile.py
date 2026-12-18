"""Compare repeated declarations of the same result across local contracts."""

import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any

from .io import load_contract
from .metadata import TOOL_NAME, TOOL_VERSION
from .validator import validate_contract

REQUIRED = (
    "claim.metric.name", "claim.metric.unit", "claim.metric.definition",
    "claim.population", "claim.time_window",
)
OPTIONAL = (
    "claim.metric.denominator", "claim.comparison.baseline",
    "claim.comparison.comparison", "evidence.estimate.scale",
    "evidence.estimate.baseline_value", "evidence.estimate.value",
)
NUMERIC = {"evidence.estimate.value", "evidence.estimate.baseline_value"}


def _read(contract: dict, path: str) -> str | int | float | None:
    value = contract
    for part in path.split("."):
        if value is None:
            return None
        if not isinstance(value, dict):
            raise ValueError(f"Expected a mapping on the path to {path}")
        value = value.get(part)
    if value is None:
        return None
    if path in NUMERIC:
        if type(value) is int or (type(value) is float and math.isfinite(value)):
            return value
        raise ValueError(f"{path} must be a finite number")
    if not isinstance(value, str):
        raise ValueError(f"{path} must be text")
    return value if value.strip() else None


def reconcile(directory: Path) -> dict[str, Any]:
    groups = defaultdict(dict)
    reports = {}
    for file in sorted(directory.iterdir()):
        if file.suffix.lower() not in {".yaml", ".yml", ".json"}:
            continue
        if file.is_symlink() or not file.is_file():
            raise ValueError(f"Expected a regular contract file: {file.name}")
        try:
            contract = load_contract(file)
            group = _read(contract, "reconciliation_id")
            if not group or group != group.strip():
                raise ValueError("Provide a nonblank reconciliation_id without surrounding spaces")
            groups[group][file.name] = {
                path: _read(contract, path) for path in REQUIRED + OPTIONAL
            }
            reports[file.name] = validate_contract(contract).to_dict()
        except (ValueError, TypeError) as exc:
            raise ValueError(f"{file.name}: {exc}") from exc

    if not reports:
        raise ValueError("No YAML or JSON contracts found")

    comparisons = []
    for group, rows in sorted(groups.items()):
        findings = []
        if len(rows) < 2:
            findings.append({"kind": "unpaired"})
        else:
            for path in REQUIRED + OPTIONAL:
                values = {name: row[path] for name, row in rows.items()}
                present = set(values.values()) - {None}
                if len(present) > 1:
                    findings.append({"kind": "difference", "path": path, "values": values})
                needs_scale = path == "evidence.estimate.scale" and any(
                    row["evidence.estimate.value"] is not None for row in rows.values()
                )
                if None in values.values() and (present or path in REQUIRED or needs_scale):
                    findings.append({"kind": "missing", "path": path, "values": values})
        comparisons.append({"id": group, "files": list(rows), "findings": findings})

    return {
        "type": "claim_contract.reconciliation",
        "schema_version": "1.0",
        "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
        "scientific_validation": False,
        "scope_notice": "Differences require human interpretation. Agreement cannot establish validity.",
        "not_evaluated": ["group membership accuracy", "underlying data", "claim prose"],
        "reports": reports,
        "groups": comparisons,
    }


def format_reconciliation(result: dict) -> str:
    lines = ["Declared minimum contracts"]
    for name, report in result["reports"].items():
        lines.append(f"  {report['verdict']}  {name}  ({report['profile']})")
        for finding in report["findings"]:
            lines.append(f"    {finding['severity']} {finding['rule_id']}  {finding['message']}")
    for group in result["groups"]:
        lines.append(f"\n{group['id']}  ({', '.join(group['files'])})")
        if not group["findings"]:
            lines.append("  No differences found in the compared fields.")
        for finding in group["findings"]:
            if finding["kind"] == "unpaired":
                lines.append("  Unpaired contract. No comparison performed.")
                continue
            lines.append(f"  {finding['kind'].upper()}  {finding['path']}")
            for name, value in finding["values"].items():
                display = "<missing>" if value is None else json.dumps(value, ensure_ascii=False)
                lines.append(f"    {name}  {display}")
    return "\n".join([*lines, "", result["scope_notice"]])
