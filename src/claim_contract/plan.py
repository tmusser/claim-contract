"""Read-only evidence requests derived from actual validator findings."""

from typing import Any

from .models import Finding, Severity
from .validator import validate_contract

# Each entry pairs a suggested investigation with the artifact to request.
_REQUESTS = {
    "CC101": ("Compare the analysis query with the versioned metric definition.",
              "Metric version, numerator, denominator, exclusions and lock date"),
    "CC102": ("Count missing observations by cohort and compare inclusion rules.",
              "Missingness counts, denominators and handling decisions"),
    "CC201": ("Trace both group definitions to the analysis filters.",
              "Baseline and comparison eligibility rules and periods"),
    "CC202": ("Retrieve the baseline for the same metric, population and window.",
              "Source-linked baseline estimate with units and denominator"),
    "CC203": ("Inspect the fitted model or resampling output for this estimate.",
              "Uncertainty method and interval or standard error with units"),
    "CC204": ("Compare cohort sizes and segment shares before and after the change.",
              "Mix table by window with counts, shares and inclusion rules"),
    "CC205": ("Inventory all outcomes, variants and segments considered before selection.",
              "Test family, comparison count and adjustment method or rationale"),
    "CC206": ("Trace the magnitude statement to the original analysis output.",
              "Numeric estimate, scale, units and reference group"),
    "CC301": ("Ask a qualified reviewer to compare the exact wording with the design.",
              "Design record and reviewer assessment of causal support"),
    "CC302": ("Review the identification strategy and threats to its assumptions.",
              "Assumptions, diagnostics and unresolved threats"),
    "CC303": ("Compare assignment logs with the randomization protocol.",
              "Allocation counts, discrepancies and assignment checks"),
    "CC304": ("Review alternative explanations for the observed change.",
              "Documented observational limitations and unresolved confounders"),
    "CC305": ("Route the claim and supporting analysis to a qualified human reviewer.",
              "Reviewer assessment, rationale and unresolved concerns"),
}


def _request(finding: Finding, index: int) -> dict[str, Any]:
    investigation, artifact = _REQUESTS.get(
        finding.rule_id,
        (f"Check {finding.path} against the original analysis records.",
         f"Source reference and documented value or decision for {finding.path}"),
    )
    return {
        "finding_index": index,
        "rule_id": finding.rule_id,
        "path": finding.path,
        "severity": finding.severity.value,
        "route": "human_review" if finding.rule_id in {"CC301", "CC302", "CC304", "CC305"}
                 else "evidence_collection",
        "investigation": investigation,
        "requested_artifact": artifact,
    }


def build_plan(contract: dict[str, Any]) -> dict[str, Any]:
    report = validate_contract(contract)
    validation = report.to_dict()
    ordered = sorted(enumerate(report.findings), key=lambda pair: pair[1].severity != Severity.BLOCK)
    return {
        "type": "claim_contract.evidence_plan",
        "schema_version": "1.0",
        "tool": validation["tool"],
        "scientific_validation": False,
        "automatic_adjudication": False,
        "scope_notice": "Requests only. Cite original sources and leave unavailable evidence "
                        "unresolved. A plan cannot change the verdict or validate the science.",
        "not_evaluated": validation["not_evaluated"],
        "validation": validation,
        "requests": [_request(finding, index) for index, finding in ordered],
    }


def format_plan(plan: dict[str, Any]) -> str:
    report = plan["validation"]
    lines = [
        f"Declared minimum contract ({report['profile']})  {report['verdict']}",
        report["claim_text"],
    ]
    if not plan["requests"]:
        lines.append("No evidence requests from the implemented rules.")
    for number, item in enumerate(plan["requests"], 1):
        finding = report["findings"][item["finding_index"]]
        route = item["route"].replace("_", " ")
        lines.extend([
            "",
            f"{number}. {item['severity']} {item['rule_id']}  {item['path']}  [{route}]",
            f"   {finding['message']}",
            f"   {item['investigation']}",
            f"   Request: {item['requested_artifact']}",
        ])
    return "\n".join([*lines, "", plan["scope_notice"]])
