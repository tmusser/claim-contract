"""Bundled one-command gallery, driven by the real deterministic rule engine.

All supplied contracts contain synthetic declarations, not verified measurements.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from importlib.resources import files
from pathlib import Path
from typing import Any

import yaml

from .metadata import TOOL_NAME, TOOL_VERSION
from .validator import validate_contract


DEMO_TYPE = "claim_contract.demo"
DEMO_SCOPE = (
    "Illustrative declarations checked by installed minimum-v0.1 rules. "
    "READY, REVIEW and BLOCK are contract statuses, not scientific validation, "
    "evidence verification, publication approval or conclusions about real data."
)
# Keep these fixtures in sync with tests/test_examples.py.
CASE_SPECS = (
    ("ready", "Descriptive result", "READY", (),
     "The declarations satisfy the implemented minimum contract."),
    ("review", "Comparison needs review", "REVIEW", ("CC203",),
     "The comparison has no declared uncertainty."),
    ("block", "Causal overclaim", "BLOCK",
     ("CC203", "CC204", "CC301", "CC304"),
     "A before/after observational design does not justify causal language."),
)
COLORS = {"READY": "\x1b[32m", "REVIEW": "\x1b[33m", "BLOCK": "\x1b[31m"}
RESET = "\x1b[0m"


def _fixture(name: str) -> bytes:
    return files("claim_contract").joinpath("demo_cases", f"{name}.yaml").read_bytes()


def _run_cases(selection: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for name, label, expected, rules, description in CASE_SPECS:
        if selection != "all" and selection != name:
            continue
        contract = yaml.safe_load(_fixture(name))
        if not isinstance(contract, dict):
            raise ValueError(f"Invalid bundled demo fixture: {name}.")
        report = validate_contract(contract)
        emitted = {finding.rule_id for finding in report.findings}
        if report.verdict.value != expected or emitted != set(rules):
            raise ValueError(
                f"Bundled demo '{name}' drifted from its expected validator behavior."
            )
        items.append({
            "case": name, "label": label, "description": description,
            "contract": contract, "report": report.to_dict(),
        })
    return items


def _export(destination: Path, cases: list[dict[str, Any]]) -> None:
    """Create a new gallery directory without clobbering any user files."""
    if destination.exists() or destination.is_symlink():
        raise ValueError(f"Export destination already exists: {destination}")
    if not destination.parent.is_dir():
        raise ValueError(f"Export parent does not exist: {destination.parent}")
    with tempfile.TemporaryDirectory(
        prefix=".claim-contract-demo-", dir=destination.parent
    ) as temporary:
        staged = Path(temporary) / "gallery"
        staged.mkdir()
        for item in cases:
            (staged / f"{item['case']}.yaml").write_bytes(_fixture(item["case"]))
        (staged / "README.md").write_text(
            "# Synthetic claim-contract examples\n\n"
            "These fictional contract declarations are not independent evidence. "
            "READY is not scientific validation or publication approval.\n\n"
            "Edit each sample using real, supported analytical declarations, "
            "then run claim-contract validate path/to/contract.yaml. "
            "Do not reuse the fictional sample sizes or evidence fields.\n",
            encoding="utf-8",
        )
        if destination.exists() or destination.is_symlink():
            raise ValueError(f"Export destination already exists: {destination}")
        staged.rename(destination)


def _color(text: str, verdict: str, use_color: bool) -> str:
    return COLORS[verdict] + text + RESET if use_color else text


def _as_text(
    cases: list[dict[str, Any]], use_color: bool, export: Path | None
) -> str:
    lines = [
        "CLAIM-CONTRACT / THE VERDICT GALLERY",
        "Synthetic examples, real deterministic checks. No model judgments.",
        "",
    ]
    for item in cases:
        report = item["report"]
        status = report["verdict"]
        lines.extend([
            f"{_color(status, status, use_color)}  |  {item['label']}",
            f"  Claim: {item['contract']['claim']['text']}",
            f"  Why: {item['description']}",
        ])
        if not report["findings"]:
            lines.append("  No REVIEW or BLOCK rules fired.")
        else:
            for f in report["findings"]:
                lines.extend([
                    f"  {f['severity']} {f['rule_id']} - {f['message']}",
                    f"    Next: {f['action']}",
                ])
        lines.append("")
    lines.extend([
        "Boundary: " + DEMO_SCOPE,
        "Try: claim-contract demo --case block --format markdown",
    ])
    if export is not None:
        lines.extend([
            f"Exported editable fictional YAML to: {export}",
            "Replace invented evidence fields with real declarations before use.",
        ])
    return "\n".join(lines)


def _as_markdown(cases: list[dict[str, Any]], export: Path | None) -> str:
    lines = [
        "# Claim-contract verdict gallery", "",
        "> " + DEMO_SCOPE, "",
    ]
    for item in cases:
        report = item["report"]
        lines.extend([
            f"## {report['verdict']} — {item['label']}", "",
            f"**Claim:** {item['contract']['claim']['text']}", "",
            f"**Why:** {item['description']}", "",
        ])
        if not report["findings"]:
            lines.extend(["No REVIEW or BLOCK rules fired.", ""])
        else:
            for f in report["findings"]:
                lines.extend([
                    f"- **{f['severity']} {f['rule_id']}** ({f['path']}): {f['message']}",
                    f"  - Next: {f['action']}",
                ])
            lines.append("")
    if export is not None:
        lines.extend([
            f"Exported synthetic contracts to: {export}.",
            "The sample declarations are fictional and must be replaced for real use.",
        ])
    return "\n".join(lines)


def demo(
    selection: str = "all",
    output_format: str = "text",
    export: str | None = None,
    color: str = "auto",
) -> str:
    if selection not in ("all", *(row[0] for row in CASE_SPECS)):
        raise ValueError(f"Unsupported demo case: {selection}")
    if output_format not in ("text", "markdown", "json"):
        raise ValueError(f"Unsupported demo format: {output_format}")
    if color not in ("auto", "always", "never"):
        raise ValueError(f"Unsupported color option: {color}")
    cases = _run_cases(selection)
    destination = Path(export) if export is not None else None
    if destination is not None:
        _export(destination, cases)
    if output_format == "json":
        return json.dumps({
            "schema_version": "1.0", "type": DEMO_TYPE,
            "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
            "scope_notice": DEMO_SCOPE, "scientific_validation": False,
            "automatic_adjudication": False, "cases": cases,
            "exported_to": str(destination) if destination is not None else None,
        }, indent=2, sort_keys=True, allow_nan=False)
    if output_format == "markdown":
        return _as_markdown(cases, destination)
    use_color = (
        color == "always"
        or (
            color == "auto" and sys.stdout.isatty()
            and "NO_COLOR" not in os.environ
        )
    )
    return _as_text(cases, use_color and color != "never", destination)
