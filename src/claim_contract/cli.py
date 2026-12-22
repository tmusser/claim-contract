from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping
from dataclasses import asdict
from pathlib import Path

import yaml

from .assumptions_audit import (
    AUDIT_TYPE as ASSUMPTIONS_AUDIT_TYPE,
    SCOPE_NOTICE as ASSUMPTIONS_AUDIT_NOTICE,
    audit_assumptions,
    format_assumptions_audit,
)
from .assumptions_inspect import (
    ASSUMPTIONS_INSPECTION_TYPE,
    ASSUMPTIONS_SCOPE_NOTICE,
    ASSUMPTION_STATUSES,
    format_assumptions_inspection,
    inspect_assumptions,
)
from .binding import (
    build_contract_binding,
    build_profile_manifest_binding,
    contract_binding_from_dict,
    profile_manifest_binding_from_dict,
)
from .contract_diff import ContractDiff, build_contract_diff
from .claim_graph import add_graph_subparser, run_prune_command
from .claim_ui import (
    DEFAULT_GRAPH_PATH as DEFAULT_UI_GRAPH_PATH,
    DEFAULT_LEDGER_PATH as DEFAULT_UI_LEDGER_PATH,
    DEFAULT_PROVENANCE_PATH,
    DEFAULT_UI_BUNDLE_PATH,
    write_claim_ui_bundle,
)
from .dag_cli import add_dag_subparser, run_dag_command
from .demo import demo
from .formatters import format_json, format_json_error, format_text
from .handoff import build_chart_handoff, handoff_exit_code
from .io import load_contract
from .ledger import (
    LEDGER_STATUSES,
    LedgerInspection,
    inspect_ledger,
    verify_pinned_provenance,
)
from .metadata import (
    REPORT_SCHEMA_VERSION,
    REPORT_TYPE,
    TOOL_NAME,
    TOOL_VERSION,
)
from .models import Verdict
from .packet_consistency import PACKET_VERIFY_SCOPE_NOTICE, verify_packet_consistency
from .packet_links import PACKET_SCOPE_NOTICE, check_packet_links
from .packet_manifest import (
    INPUT_EXCEPTIONS as MANIFEST_INPUT_EXCEPTIONS,
    SCOPE_NOTICE as MANIFEST_SCOPE_NOTICE,
    ManifestFailure,
    create_manifest,
    verify_manifest,
)
from .profile_diff import ProfileDiff, build_profile_diff, load_profile_manifest
from .profiles import ProfileManifest, get_profile_manifest
from .receipts import (
    format_evidence_receipt_inspection_text,
    inspect_evidence_receipts,
    load_evidence_receipts,
)
from .review_audit import SCOPE_NOTICE as REVIEW_AUDIT_NOTICE, audit_review
from .plan import build_plan, format_plan
from .reconcile import format_reconciliation, reconcile
from .stress import format_stress, stress
from .trace import build_rule_trace, format_rule_trace_text
from .validator import validate_contract


DEFAULT_LEDGER_PATH = "claims/ledger.yaml"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=TOOL_NAME,
        description="Validate a declared minimum contract for an analytical claim.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"{TOOL_NAME} {TOOL_VERSION}",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    demos = subparsers.add_parser(
        "demo", help="Show READY/REVIEW/BLOCK using bundled synthetic contracts."
    )
    demos.add_argument(
        "--case", choices=("all", "ready", "review", "block"), default="all",
        help="Show all three examples (default), or select one.",
    )
    demo_output = demos.add_mutually_exclusive_group()
    demo_output.add_argument("--format", choices=("text", "markdown", "json"))
    demo_output.add_argument(
        "--json", action="store_const", const="json", dest="format",
    )
    demos.set_defaults(format="text")
    demos.add_argument(
        "--color", choices=("auto", "always", "never"), default="auto",
        help="Colorize text in terminals (NO_COLOR disables automatic color).",
    )
    demos.add_argument(
        "--export", metavar="NEW_DIR",
        help="Copy fictional example YAML into a new, non-existing directory.",
    )

    validate = subparsers.add_parser("validate", help="Validate a YAML or JSON contract.")
    validate.add_argument(
        "contract",
        help="Path to the contract file, or - to read YAML/JSON from stdin.",
    )
    output = validate.add_mutually_exclusive_group()
    output.add_argument(
        "--format",
        choices=("text", "json"),
        dest="format",
        help="Output format.",
    )
    output.add_argument(
        "--json",
        action="store_const",
        const="json",
        dest="format",
        help="Shortcut for --format json.",
    )
    validate.set_defaults(format="text")
    validate.add_argument(
        "--warnings-as-errors",
        action="store_true",
        help="Exit 1 for REVIEW as well as BLOCK.",
    )

    planner = subparsers.add_parser(
        "plan", help="Turn validation findings into evidence and human review requests."
    )
    planner.add_argument("contract", help="YAML or JSON contract, or - for stdin.")
    plan_output = planner.add_mutually_exclusive_group()
    plan_output.add_argument("--format", choices=("text", "json"), default="text")
    plan_output.add_argument("--json", action="store_const", dest="format", const="json")

    compare = subparsers.add_parser(
        "reconcile", help="Compare contracts that share a reconciliation_id."
    )
    compare.add_argument("directory", type=Path)
    compare.add_argument("--fail-on-difference", action="store_true",
                         help="Exit 1 for differences, missing fields or unpaired claims.")
    formats = compare.add_mutually_exclusive_group()
    formats.add_argument("--format", choices=("text", "json"), default="text")
    formats.add_argument("--json", action="store_const", dest="format", const="json")

    probe = subparsers.add_parser(
        "stress", help="Revalidate after removing one evidence field at a time."
    )
    probe.add_argument("contract", help="YAML or JSON contract, or - for stdin.")
    output = probe.add_mutually_exclusive_group()
    output.add_argument("--format", choices=("text", "json"), default="text")
    output.add_argument("--json", action="store_const", dest="format", const="json")

    trace = subparsers.add_parser(
        "trace",
        help="Inspect deterministic rule applicability and outcomes for a contract.",
    )
    trace.add_argument(
        "contract",
        help="Path to the contract file, or - to read YAML/JSON from stdin.",
    )
    trace_output = trace.add_mutually_exclusive_group()
    trace_output.add_argument(
        "--format",
        choices=("text", "json"),
        dest="format",
        help="Output format.",
    )
    trace_output.add_argument(
        "--json",
        action="store_const",
        const="json",
        dest="format",
        help="Shortcut for --format json.",
    )
    trace.set_defaults(format="text")

    packet = subparsers.add_parser("packet", help="Inspect Markdown review packets.")
    packet_commands = packet.add_subparsers(dest="packet_command", required=True)
    packet_check = packet_commands.add_parser("check", help="Check packet link integrity.")
    packet_check.add_argument("markdown", help="Path to the Markdown packet.")
    packet_output = packet_check.add_mutually_exclusive_group()
    packet_output.add_argument("--format", choices=("text", "json"), help="Output format.")
    packet_output.add_argument(
        "--json",
        action="store_const",
        const="json",
        dest="format",
        help="Shortcut for --format json.",
    )
    packet_check.set_defaults(format="text")

    packet_verify = packet_commands.add_parser(
        "verify", help="Compare the explicit packet summary with contracts and validator reports."
    )
    packet_verify.add_argument("markdown", help="Path to the Markdown packet.")
    packet_verify_output = packet_verify.add_mutually_exclusive_group()
    packet_verify_output.add_argument(
        "--format", choices=("text", "json"), help="Output format."
    )
    packet_verify_output.add_argument(
        "--json", action="store_const", const="json", dest="format",
        help="Shortcut for --format json.",
    )
    packet_verify.set_defaults(format="text")

    manifest = packet_commands.add_parser("manifest", help="Snapshot and verify portable packet directories.")
    manifests = manifest.add_subparsers(dest="manifest_command", required=True)
    create = manifests.add_parser("create", help="Create a manifest after packet checks pass.")
    verify = manifests.add_parser("verify", help="Check a packet against its saved manifest.")
    for command in (create, verify):
        command.add_argument("directory", help="Dedicated directory containing packet.md.")
        command.add_argument("--json", action="store_true", help="Emit JSON diagnostics.")
    verify.add_argument("--expected-sha256", help="Caller-retained SHA-256 of the manifest file.")

    audit = packet_commands.add_parser(
        "audit", help="Reconcile assigned review checks with returned work records."
    )
    audit.add_argument("directory", help="Returned packet directory.")
    audit.add_argument("--task", required=True, help="Caller-retained structured YAML assignment.")
    audit.add_argument("--baseline", required=True, help="Caller-retained baseline contract directory.")
    audit_output = audit.add_mutually_exclusive_group()
    audit_output.add_argument("--format", choices=("text", "json"))
    audit_output.add_argument("--json", action="store_const", const="json", dest="format")
    audit.set_defaults(format="text")

    receipts = subparsers.add_parser(
        "receipts",
        help="Inspect retained repository refs for declared evidence fields.",
    )
    receipts_commands = receipts.add_subparsers(
        dest="receipts_command",
        required=True,
    )
    receipts_inspect = receipts_commands.add_parser(
        "inspect",
        help="Inspect evidence-receipt coverage and pinned-ref integrity.",
    )
    receipts_inspect.add_argument(
        "contract",
        help="Path to the YAML/JSON contract. Stdin is not supported for receipt inspection.",
    )
    receipts_inspect.add_argument(
        "receipts",
        help="Path to a YAML/JSON evidence-receipts sidecar.",
    )
    receipts_output = receipts_inspect.add_mutually_exclusive_group()
    receipts_output.add_argument(
        "--format",
        choices=("text", "json"),
        dest="format",
        help="Output format.",
    )
    receipts_output.add_argument(
        "--json",
        action="store_const",
        const="json",
        dest="format",
        help="Shortcut for --format json.",
    )
    receipts_inspect.set_defaults(format="text")

    contract = subparsers.add_parser(
        "contract",
        help="Inspect differences between parsed analytical contracts.",
    )
    contract_commands = contract.add_subparsers(dest="contract_command", required=True)
    contract_diff = contract_commands.add_parser(
        "diff",
        help="Compare two parsed contracts and their validation verdicts.",
    )
    contract_diff.add_argument(
        "before",
        help="Earlier YAML/JSON contract path, or - to read it from stdin.",
    )
    contract_diff.add_argument(
        "after",
        help="Later YAML/JSON contract path, or - to read it from stdin.",
    )
    contract_diff_output = contract_diff.add_mutually_exclusive_group()
    contract_diff_output.add_argument(
        "--format",
        choices=("text", "json"),
        dest="format",
        help="Output format.",
    )
    contract_diff_output.add_argument(
        "--json",
        action="store_const",
        const="json",
        dest="format",
        help="Shortcut for --format json.",
    )
    contract_diff.set_defaults(format="text")
    contract_diff.add_argument(
        "--fail-on-change",
        action="store_true",
        help="Exit 1 when parsed contract fields differ, regardless of verdicts.",
    )

    handoff = subparsers.add_parser(
        "handoff",
        help="Emit bounded downstream handoff artifacts.",
    )
    handoff_commands = handoff.add_subparsers(dest="handoff_command", required=True)
    chart_handoff = handoff_commands.add_parser(
        "chart",
        help="Emit a bounded JSON claim context for chart-contract.",
    )
    chart_handoff.add_argument(
        "contract",
        help="Path to the YAML or JSON contract, or - to read from stdin.",
    )
    chart_handoff.add_argument(
        "--warnings-as-errors",
        action="store_true",
        help="Exit 1 for REVIEW as well as BLOCK while still emitting the handoff.",
    )

    profile = subparsers.add_parser(
        "profile",
        help="Inspect versioned validation-profile metadata.",
    )
    profile_commands = profile.add_subparsers(dest="profile_command", required=True)
    profile_show = profile_commands.add_parser(
        "show",
        help="Show the machine-readable rule manifest for a profile.",
    )
    profile_show.add_argument("profile", help="Profile name, for example minimum-v0.1.")
    profile_output = profile_show.add_mutually_exclusive_group()
    profile_output.add_argument(
        "--format",
        choices=("text", "json"),
        dest="format",
        help="Output format.",
    )
    profile_output.add_argument(
        "--json",
        action="store_const",
        const="json",
        dest="format",
        help="Shortcut for --format json.",
    )
    profile_show.set_defaults(format="text")

    profile_diff = profile_commands.add_parser(
        "diff",
        help="Compare two saved machine-readable profile manifests.",
    )
    profile_diff.add_argument("before", help="Earlier profile-manifest JSON path.")
    profile_diff.add_argument("after", help="Later profile-manifest JSON path.")
    profile_diff_output = profile_diff.add_mutually_exclusive_group()
    profile_diff_output.add_argument(
        "--format",
        choices=("text", "json"),
        dest="format",
        help="Output format.",
    )
    profile_diff_output.add_argument(
        "--json",
        action="store_const",
        const="json",
        dest="format",
        help="Shortcut for --format json.",
    )
    profile_diff.set_defaults(format="text")

    assumptions = subparsers.add_parser(
        "assumptions",
        help="Inspect a bound assumptions-ledger sidecar without changing verdicts.",
    )
    assumption_commands = assumptions.add_subparsers(
        dest="assumptions_command", required=True,
    )
    for action in ("list", "show", "verify", "audit"):
        cmd = assumption_commands.add_parser(
            action,
            help={
                "list": "List recorded assumption states and inspect identity drift.",
                "show": "Show one recorded assumption by stable ID.",
                "verify": "Gate on exact contract/profile-manifest binding mismatches.",
                "audit": "Check local supersession and recorded lifecycle chronology.",
            }[action],
        )
        cmd.add_argument("ledger", help="Path to the v1 assumptions ledger YAML or JSON.")
        if action == "show":
            cmd.add_argument("assumption_id", help="Exact stable assumption ID.")
        cmd.add_argument("--contract", required=True, help="Current analytical contract path.")
        cmd.add_argument(
            "--profile-manifest",
            help="Optional saved profile-manifest JSON for historical identity checks.",
        )
        if action == "audit":
            cmd.add_argument(
                "--warnings-as-errors", action="store_true",
                help="Make lifecycle warnings fail in addition to errors and binding drift.",
            )
        if action == "list":
            cmd.add_argument(
                "--status", choices=ASSUMPTION_STATUSES,
                help="Filter recorded assumption statuses (does not change binding checks).",
            )
        output = cmd.add_mutually_exclusive_group()
        output.add_argument("--format", choices=("text", "json"))
        output.add_argument(
            "--json", action="store_const", const="json", dest="format",
        )
        cmd.set_defaults(format="text")

    ledger = subparsers.add_parser(
        "ledger",
        help="Inspect repository claim-ledger metadata.",
    )
    ledger_commands = ledger.add_subparsers(dest="ledger_command", required=True)
    ledger_verify = ledger_commands.add_parser(
        "verify",
        help="Verify commit-pinned ledger context references.",
    )
    ledger_verify.add_argument("ledger", help="Path to claims/ledger.yaml or equivalent.")

    ledger_list = ledger_commands.add_parser(
        "list",
        help="List recorded ledger claims without adjudicating them.",
    )
    ledger_list.add_argument(
        "ledger",
        nargs="?",
        default=DEFAULT_LEDGER_PATH,
        help=f"Ledger path (default: {DEFAULT_LEDGER_PATH}).",
    )
    ledger_list.add_argument(
        "--status",
        help="Filter by recorded status: " + ", ".join(LEDGER_STATUSES) + ".",
    )
    ledger_list_output = ledger_list.add_mutually_exclusive_group()
    ledger_list_output.add_argument(
        "--format",
        choices=("text", "json"),
        dest="format",
        help="Output format.",
    )
    ledger_list_output.add_argument(
        "--json",
        action="store_const",
        const="json",
        dest="format",
        help="Shortcut for --format json.",
    )
    ledger_list.set_defaults(format="text")

    ledger_show = ledger_commands.add_parser(
        "show",
        help="Show one recorded ledger claim without adjudicating it.",
    )
    ledger_show.add_argument("claim_id", help="Recorded claim ID, for example CCL-002.")
    ledger_show.add_argument(
        "ledger",
        nargs="?",
        default=DEFAULT_LEDGER_PATH,
        help=f"Ledger path (default: {DEFAULT_LEDGER_PATH}).",
    )
    ledger_show_output = ledger_show.add_mutually_exclusive_group()
    ledger_show_output.add_argument(
        "--format",
        choices=("text", "json"),
        dest="format",
        help="Output format.",
    )
    ledger_show_output.add_argument(
        "--json",
        action="store_const",
        const="json",
        dest="format",
        help="Shortcut for --format json.",
    )
    ledger_show.set_defaults(format="text")

    ui = subparsers.add_parser(
        "ui",
        help="Export read-only data for the optional React claim map.",
    )
    ui_commands = ui.add_subparsers(dest="ui_command", required=True)
    ui_export = ui_commands.add_parser(
        "export",
        help="Fuse ledger, graph, and optional provenance into the UI JSON bundle.",
    )
    ui_export.add_argument(
        "--ledger",
        default=DEFAULT_UI_LEDGER_PATH,
        help=f"Ledger path (default: {DEFAULT_UI_LEDGER_PATH}).",
    )
    ui_export.add_argument(
        "--graph",
        default=DEFAULT_UI_GRAPH_PATH,
        help=f"Claim graph path (default: {DEFAULT_UI_GRAPH_PATH}).",
    )
    ui_export.add_argument(
        "--provenance",
        default=None,
        help=(
            "Optional provenance sidecar path. When omitted, "
            f"{DEFAULT_PROVENANCE_PATH} is used if it exists."
        ),
    )
    ui_export.add_argument(
        "--out",
        default=DEFAULT_UI_BUNDLE_PATH,
        help=f"Output JSON path (default: {DEFAULT_UI_BUNDLE_PATH}).",
    )

    report = subparsers.add_parser(
        "report",
        help="Inspect durable validation reports.",
    )
    report_commands = report.add_subparsers(dest="report_command", required=True)
    report_verify = report_commands.add_parser(
        "verify",
        help="Verify that a saved JSON report is bound to a contract.",
    )
    report_verify.add_argument("report", help="Path to a saved JSON validation report.")
    report_verify.add_argument(
        "--contract",
        required=True,
        help="Current YAML/JSON contract path, or - to read the contract from stdin.",
    )
    report_verify.add_argument(
        "--profile-manifest",
        help=(
            "Saved profile-manifest JSON to compare with the report's bound profile "
            "identity instead of the currently installed profile."
        ),
    )

    add_graph_subparser(subparsers)
    add_dag_subparser(subparsers)

    return parser


def _run_rule_trace(contract_path: str, output_format: str) -> int:
    try:
        contract = load_contract(contract_path)
        trace = build_rule_trace(contract)
    except (FileNotFoundError, ValueError, TypeError) as exc:
        message = f"Input error: {exc}"
        if output_format == "json":
            print(format_json_error(message))
        else:
            print(message, file=sys.stderr)
        return 2

    if output_format == "json":
        print(json.dumps(trace.to_dict(), indent=2, sort_keys=True))
    else:
        print(format_rule_trace_text(trace))

    # Trace is an inspection command, not a verdict gate. A successfully produced
    # trace exits 0 even when the underlying validator verdict is REVIEW or BLOCK.
    return 0


def _run_packet_check(markdown_path: str, output_format: str) -> int:
    payload = {
        "schema_version": "1.0",
        "type": "claim_contract.packet_link_check",
        "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
        "scope_notice": PACKET_SCOPE_NOTICE,
    }
    try:
        failures = check_packet_links(Path(markdown_path))
    except (OSError, ValueError) as exc:
        message = f"Input error: {exc}"
        if output_format == "json":
            payload["error"] = {"message": message}
            print(json.dumps(payload, indent=2, sort_keys=True))
        else:
            print(message, file=sys.stderr)
            print(PACKET_SCOPE_NOTICE, file=sys.stderr)
        return 2

    if output_format == "json":
        payload["failures"] = [asdict(failure) for failure in failures]
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(PACKET_SCOPE_NOTICE)
        for failure in failures:
            print(f"Line {failure.line}: {failure.target} ({failure.reason})")
    return 1 if failures else 0


def _run_packet_verify(markdown_path: str, output_format: str) -> int:
    payload = {
        "schema_version": "1.0",
        "type": "claim_contract.packet_consistency_check",
        "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
        "scope_notice": PACKET_VERIFY_SCOPE_NOTICE,
        "scientific_validation": False,
        "automatic_adjudication": False,
    }
    try:
        inspection = verify_packet_consistency(Path(markdown_path))
    except (OSError, ValueError) as exc:
        message = f"Input error: {exc}"
        if output_format == "json":
            payload["error"] = {"message": message}
            print(json.dumps(payload, indent=2, sort_keys=True))
        else:
            print(message, file=sys.stderr)
            print(PACKET_VERIFY_SCOPE_NOTICE, file=sys.stderr)
        return 2

    payload.update(inspection.to_dict())
    if output_format == "json":
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(PACKET_VERIFY_SCOPE_NOTICE)
        print(f"Validation summary rows checked: {inspection.rows_checked}")
        for failure in inspection.failures:
            print(f"Line {failure.line}: {failure.code} {failure.target} ({failure.reason})")
    return 1 if inspection.failures else 0


def _run_packet_manifest(args) -> int:
    payload = {
        "schema_version": "1.0",
        "type": "claim_contract.packet_manifest_check",
        "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
        "scope_notice": MANIFEST_SCOPE_NOTICE,
        "scientific_validation": False,
        "operation": args.manifest_command,
    }
    try:
        directory = Path(args.directory)
        if args.manifest_command == "create":
            result = create_manifest(directory)
        else:
            result = verify_manifest(directory, args.expected_sha256)
        payload.update(result)
        code = 1 if result["failures"] else 0
    except ManifestFailure as exc:
        payload["failures"] = [{"code": "INVALID_PACKET", "reason": str(exc)}]
        code = 1
    except MANIFEST_INPUT_EXCEPTIONS as exc:
        payload["error"] = {"message": str(exc)}
        code = 2
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(MANIFEST_SCOPE_NOTICE)
        if "manifest_sha256" in payload:
            print(f"Manifest SHA-256: {payload['manifest_sha256']}")
            print(f"Artifacts checked: {payload['artifacts_checked']}")
        for failure in payload.get("failures", []):
            print(f"{failure['code']}: {failure.get('path', failure.get('reason', ''))}")
        if "error" in payload:
            print(payload["error"]["message"], file=sys.stderr)
    return code


def _run_review_audit(args) -> int:
    try:
        payload = audit_review(Path(args.directory), Path(args.task), Path(args.baseline))
        code = 1 if payload["failures"] else 0
    except (OSError, ValueError, TypeError, RecursionError, yaml.YAMLError) as exc:
        payload = {
            "schema_version": "1.0",
            "type": "claim_contract.review_work_audit",
            "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
            "scope_notice": REVIEW_AUDIT_NOTICE,
            "scientific_validation": False,
            "analytical_completion_verified": False,
            "error": {"message": str(exc)},
        }
        code = 2
    if args.format == "json":
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(REVIEW_AUDIT_NOTICE)
        if "error" in payload:
            print(payload["error"]["message"], file=sys.stderr)
        else:
            print(f"Recorded work status: {payload['recorded_status']}")
            print(f"Derived record status: {payload['derived_status']}")
            for status, count in payload["counts"].items():
                print(f"{status}: {count}")
            for failure in payload["failures"]:
                print(f"{failure['code']}: {failure['target']} ({failure['reason']})")
    return code


def _run_receipts_inspect(
    contract_path: str,
    receipts_path: str,
    output_format: str,
) -> int:
    try:
        contract = load_contract(contract_path)
        receipts_payload = load_evidence_receipts(receipts_path)
        inspection = inspect_evidence_receipts(
            contract,
            receipts_payload,
            contract_path=contract_path,
        )
    except (FileNotFoundError, ValueError, TypeError) as exc:
        message = f"Input error: {exc}"
        if output_format == "json":
            print(format_json_error(message))
        else:
            print(message, file=sys.stderr)
        return 2

    if output_format == "json":
        print(json.dumps(inspection.to_dict(), indent=2, sort_keys=True))
    else:
        print(format_evidence_receipt_inspection_text(inspection))

    # Missing receipts are informational coverage gaps. Exit 1 is reserved for
    # receipt-integrity failures such as binding drift or unresolved pinned refs.
    return 0 if inspection.integrity_ok else 1


def _format_contract_value(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _format_contract_diff_text(diff: ContractDiff) -> str:
    lines = [
        f"Verdict: {diff.before_verdict} -> {diff.after_verdict}",
        f"Contract changed: {'true' if diff.changed else 'false'}",
        "Scientific validation: false",
        "Automatic interpretation: false",
        "",
    ]

    if not diff.changes:
        lines.append("Changed fields: none")
        return "\n".join(lines)

    lines.append("Changed fields:")
    for change in diff.changes:
        lines.append(f"  {change.path} [{change.change_type}]")
        before = _format_contract_value(change.before) if change.before_present else "<MISSING>"
        after = _format_contract_value(change.after) if change.after_present else "<MISSING>"
        lines.append(f"    - {before}")
        lines.append(f"    + {after}")
    return "\n".join(lines)


def _run_contract_diff(
    before_path: str,
    after_path: str,
    output_format: str,
    fail_on_change: bool = False,
) -> int:
    if before_path == "-" and after_path == "-":
        message = "Input error: only one side of contract diff may read from stdin."
        if output_format == "json":
            print(format_json_error(message))
        else:
            print(message, file=sys.stderr)
        return 2

    try:
        before = load_contract(before_path)
        after = load_contract(after_path)
        diff = build_contract_diff(before, after)
    except (FileNotFoundError, ValueError, TypeError) as exc:
        message = f"Input error: {exc}"
        if output_format == "json":
            print(format_json_error(message))
        else:
            print(message, file=sys.stderr)
        return 2

    if output_format == "json":
        print(json.dumps(diff.to_dict(), indent=2, sort_keys=True))
    else:
        print(_format_contract_diff_text(diff))
    return 1 if fail_on_change and diff.changed else 0


def _format_profile_text(manifest: ProfileManifest) -> str:
    lines = [
        f"Profile: {manifest.name}",
        f"Rules: {len(manifest.rules)}",
        "Scientific validation: false",
        "",
    ]
    for rule in manifest.rules:
        lines.extend(
            [
                f"{rule.rule_id} {rule.severity.value}",
                f"  Trigger: {rule.trigger}",
                f"  Consumes: {', '.join(rule.consumed_fields)}",
                f"  Boundary: {rule.known_boundary}",
                "",
            ]
        )
    return "\n".join(lines).rstrip()


def _run_profile_show(name: str, output_format: str) -> int:
    try:
        manifest = get_profile_manifest(name)
    except ValueError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2

    if output_format == "json":
        print(json.dumps(manifest.to_dict(), indent=2, sort_keys=True))
    else:
        print(_format_profile_text(manifest))
    return 0


def _format_profile_diff_text(diff: ProfileDiff) -> str:
    lines = [
        f"Profile: {diff.before_profile} -> {diff.after_profile}",
        f"Semantic profile changed: {'true' if diff.semantic_changed else 'false'}",
        f"Tool metadata changed: {'true' if diff.tool_metadata_changed else 'false'}",
        "Automatic compatibility classification: false",
        "Profile manifest SHA-256:",
        f"  - {diff.before_binding.profile_manifest_sha256}",
        f"  + {diff.after_binding.profile_manifest_sha256}",
        "",
    ]

    if diff.profile_changes:
        lines.append("Profile fields:")
        for change in diff.profile_changes:
            lines.append(f"  {change.path}")
            lines.append(f"    - {_format_contract_value(change.before)}")
            lines.append(f"    + {_format_contract_value(change.after)}")
    else:
        lines.append("Profile fields: none")

    if diff.rules_added:
        lines.append("Rules added:")
        for rule in diff.rules_added:
            lines.append(f"  {rule['id']} {rule['severity']}")
    else:
        lines.append("Rules added: none")

    if diff.rules_removed:
        lines.append("Rules removed:")
        for rule in diff.rules_removed:
            lines.append(f"  {rule['id']} {rule['severity']}")
    else:
        lines.append("Rules removed: none")

    if diff.rules_changed:
        lines.append("Rules changed:")
        for rule in diff.rules_changed:
            lines.append(f"  {rule.rule_id}")
            for change in rule.changes:
                lines.append(f"    {change.field}")
                lines.append(f"      - {_format_contract_value(change.before)}")
                lines.append(f"      + {_format_contract_value(change.after)}")
    else:
        lines.append("Rules changed: none")

    lines.append(
        f"Rule order changed: {'true' if diff.rule_order_changed else 'false'}"
    )
    if diff.rule_order_changed:
        lines.append(f"  - {', '.join(diff.before_rule_order)}")
        lines.append(f"  + {', '.join(diff.after_rule_order)}")
    return "\n".join(lines)


def _run_assumptions(args: argparse.Namespace) -> int:
    if args.assumptions_command == "audit":
        try:
            result = audit_assumptions(
                Path(args.ledger),
                Path(args.contract),
                profile_manifest=(
                    Path(args.profile_manifest) if args.profile_manifest is not None else None
                ),
                warnings_as_errors=args.warnings_as_errors,
            )
        except (OSError, ValueError, TypeError, RecursionError, yaml.YAMLError) as exc:
            message = f"Input error: {exc}"
            if args.format == "json":
                print(json.dumps({
                    "schema_version": "1.0",
                    "type": ASSUMPTIONS_AUDIT_TYPE,
                    "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
                    "scope_notice": ASSUMPTIONS_AUDIT_NOTICE,
                    "scientific_validation": False,
                    "automatic_adjudication": False,
                    "mutates_contract": False,
                    "changes_validation_verdict": False,
                    "error": {"message": message},
                }, indent=2, sort_keys=True))
            else:
                print(message, file=sys.stderr)
                print(ASSUMPTIONS_AUDIT_NOTICE, file=sys.stderr)
            return 2
        if args.format == "json":
            print(json.dumps(result, indent=2, sort_keys=True))
        else:
            print(format_assumptions_audit(result))
        return 0 if result["passed"] else 1
    try:
        result = inspect_assumptions(
            Path(args.ledger),
            Path(args.contract),
            profile_manifest_path=(
                Path(args.profile_manifest)
                if args.profile_manifest is not None else None
            ),
            status=getattr(args, "status", None),
            assumption_id=getattr(args, "assumption_id", None),
            include_cards=args.assumptions_command != "verify",
        )
    except (OSError, ValueError, TypeError, RecursionError, yaml.YAMLError) as exc:
        message = f"Input error: {exc}"
        if args.format == "json":
            print(json.dumps({
                "schema_version": "1.0",
                "type": ASSUMPTIONS_INSPECTION_TYPE,
                "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
                "scope_notice": ASSUMPTIONS_SCOPE_NOTICE,
                "scientific_validation": False,
                "automatic_adjudication": False,
                "mutates_contract": False,
                "changes_validation_verdict": False,
                "error": {"message": message},
            }, indent=2, sort_keys=True))
        else:
            print(message, file=sys.stderr)
            print(ASSUMPTIONS_SCOPE_NOTICE, file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    else:
        print(format_assumptions_inspection(result))
    # list/show are read-only queries; a completed inspection returns 0 even if
    # its returned binding status is MISMATCH. verify gates identity mismatches.
    if args.assumptions_command == "verify" and result["binding"]["status"] != "MATCH":
        return 1
    return 0


def _run_profile_diff(before_path: str, after_path: str, output_format: str) -> int:
    try:
        before = load_profile_manifest(before_path)
        after = load_profile_manifest(after_path)
        diff = build_profile_diff(before, after)
    except (FileNotFoundError, ValueError, TypeError, RuntimeError) as exc:
        message = f"Input error: {exc}"
        if output_format == "json":
            print(format_json_error(message))
        else:
            print(message, file=sys.stderr)
        return 2

    if output_format == "json":
        print(json.dumps(diff.to_dict(), indent=2, sort_keys=True))
    else:
        print(_format_profile_diff_text(diff))
    return 0


def _run_chart_handoff(contract_path: str, warnings_as_errors: bool) -> int:
    try:
        contract = load_contract(contract_path)
        handoff = build_chart_handoff(contract)
    except (FileNotFoundError, ValueError, TypeError) as exc:
        print(format_json_error(f"Input error: {exc}"))
        return 2

    print(json.dumps(handoff.to_dict(), indent=2, sort_keys=True))
    return handoff_exit_code(handoff, warnings_as_errors=warnings_as_errors)


def _format_ledger_inspection_text(inspection: LedgerInspection) -> str:
    lines = [
        f"Ledger: {inspection.ledger_type} schema {inspection.ledger_schema_version}",
        f"Claims: {len(inspection.claims)}",
        "Automatic adjudication: false",
        f"Inspection: {inspection.mode}",
        "",
    ]

    for claim in inspection.claims:
        lines.extend(
            [
                f"{claim['id']} {claim['status']}",
                f"  Claim: {claim.get('claim', '')}",
                f"  Next adjudication: {claim.get('next_adjudication', '')}",
            ]
        )
        if inspection.mode == "show":
            judge_contract = claim.get("judge_contract")
            if isinstance(judge_contract, Mapping):
                lines.extend(
                    [
                        f"  Support if (recorded, not evaluated): {judge_contract.get('support_if', '')}",
                        f"  Refute if (recorded, not evaluated): {judge_contract.get('refute_if', '')}",
                        f"  Otherwise (recorded): {judge_contract.get('otherwise', '')}",
                    ]
                )
        lines.append("")

    return "\n".join(lines).rstrip()


def _run_ledger_inspection(
    path: str,
    output_format: str,
    *,
    status: str | None = None,
    claim_id: str | None = None,
) -> int:
    try:
        inspection = inspect_ledger(path, status=status, claim_id=claim_id)
        if output_format == "json":
            output = json.dumps(inspection.to_dict(), indent=2, sort_keys=True)
        else:
            output = _format_ledger_inspection_text(inspection)
    except (FileNotFoundError, ValueError, TypeError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2

    print(output)
    return 0


def _run_ledger_verify(path: str) -> int:
    try:
        results = verify_pinned_provenance(path)
    except (FileNotFoundError, ValueError, TypeError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2

    failed = False
    for result in results:
        if result.ok:
            print(f"{result.claim_id}: OK")
            print(f"  revision {result.revision} resolves")
            print(f"  {len(result.refs)} ref(s) resolved")
            continue

        failed = True
        print(f"{result.claim_id}: INVALID")
        if not result.revision_resolves:
            print(
                f"  revision {result.revision} is not available in the local repository"
            )
            continue

        for ref in result.invalid_refs:
            print(f"  ref {ref!r} is not a safe repository-relative path")
        for ref in result.missing_refs:
            print(f"  ref {ref} not found at {result.revision}")

    return 1 if failed else 0


def _run_ui_export(
    ledger_path: str,
    graph_path: str,
    provenance_path: str | None,
    output_path: str,
) -> int:
    resolved_provenance = provenance_path
    if resolved_provenance is None and Path(DEFAULT_PROVENANCE_PATH).exists():
        resolved_provenance = DEFAULT_PROVENANCE_PATH

    try:
        bundle = write_claim_ui_bundle(
            output_path,
            ledger_path=ledger_path,
            graph_path=graph_path,
            provenance_path=resolved_provenance,
        )
    except (FileNotFoundError, ValueError, TypeError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2

    print(f"Wrote claim map bundle: {output_path}")
    print(f"Claims: {len(bundle['claims'])}")
    print(f"Edges: {len(bundle['graph']['edges'])}")
    print("Read only: true")
    print("Scientific validation: false")
    return 0


def _load_report_payload(path: str) -> dict[str, object]:
    report_path = Path(path)
    if report_path.suffix.lower() != ".json":
        raise ValueError("Saved report must be JSON (.json).")
    if not report_path.exists():
        raise FileNotFoundError(f"Report file not found: {report_path}")

    try:
        payload = json.loads(report_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Report file is not valid JSON: {report_path}: {exc.msg}"
        ) from exc

    if not isinstance(payload, dict):
        raise ValueError("Report root must be an object/mapping.")
    return payload


def _run_report_verify(
    report_path: str,
    contract_path: str,
    profile_manifest_path: str | None = None,
) -> int:
    try:
        payload = _load_report_payload(report_path)
        if payload.get("type") != REPORT_TYPE:
            raise ValueError(
                f"Expected report type {REPORT_TYPE!r}; got {payload.get('type')!r}."
            )
        if payload.get("schema_version") != REPORT_SCHEMA_VERSION:
            raise ValueError(
                "Unsupported report schema version: "
                f"{payload.get('schema_version')!r}."
            )

        contract_metadata = payload.get("contract")
        if not isinstance(contract_metadata, Mapping):
            raise ValueError("Report does not contain contract metadata.")
        serialized_binding = contract_metadata.get("input_binding")
        if not isinstance(serialized_binding, Mapping):
            raise ValueError("Report does not contain contract.input_binding.")

        binding = contract_binding_from_dict(serialized_binding)
        contract = load_contract(contract_path)
        candidate = build_contract_binding(contract)

        serialized_profile_binding = contract_metadata.get("profile_manifest_binding")
        profile_binding = None
        profile_candidate = None
        profile_candidate_name = None
        if serialized_profile_binding is not None:
            if not isinstance(serialized_profile_binding, Mapping):
                raise ValueError(
                    "Report contract.profile_manifest_binding must be an object/mapping."
                )
            bound_profile = contract_metadata.get("profile")
            if not isinstance(bound_profile, str) or not bound_profile:
                raise ValueError(
                    "Report with profile_manifest_binding must declare contract.profile."
                )
            profile_binding = profile_manifest_binding_from_dict(
                serialized_profile_binding
            )
            if profile_manifest_path is None:
                manifest = get_profile_manifest(bound_profile).to_dict()
            else:
                manifest = load_profile_manifest(profile_manifest_path)
            profile_candidate = build_profile_manifest_binding(manifest)
            profile_candidate_name = str(manifest["profile"]["name"])
        elif profile_manifest_path is not None:
            raise ValueError(
                "Report does not contain contract.profile_manifest_binding; a supplied "
                "profile manifest cannot retroactively bind an unbound report."
            )
    except (FileNotFoundError, ValueError, TypeError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2

    contract_matches = binding == candidate
    profile_matches = (
        None
        if profile_binding is None
        else profile_binding == profile_candidate
    )
    matches = contract_matches and profile_matches is not False

    print(f"Binding: {'MATCH' if matches else 'MISMATCH'}")
    print(f"Contract SHA-256: {'MATCH' if contract_matches else 'MISMATCH'}")
    print(f"Saved SHA-256: {binding.contract_sha256}")
    print(f"Current SHA-256: {candidate.contract_sha256}")
    if profile_binding is None:
        print("Profile manifest SHA-256: UNBOUND")
    else:
        print(
            "Profile manifest SHA-256: "
            f"{'MATCH' if profile_matches else 'MISMATCH'}"
        )
        print(
            "Saved profile manifest SHA-256: "
            f"{profile_binding.profile_manifest_sha256}"
        )
        candidate_label = "Supplied" if profile_manifest_path is not None else "Current"
        print(
            f"{candidate_label} profile manifest SHA-256: "
            f"{profile_candidate.profile_manifest_sha256}"
        )
        if profile_manifest_path is not None:
            print(f"Supplied profile: {profile_candidate_name}")
    if "version" in contract_metadata:
        print(f"Bound contract version: {contract_metadata['version']}")
    if "profile" in contract_metadata:
        print(f"Bound profile: {contract_metadata['profile']}")
    return 0 if matches else 1


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "demo":
        try:
            print(demo(args.case, args.format, args.export, args.color))
        except (OSError, ValueError, TypeError, yaml.YAMLError) as exc:
            message = f"Demo input error: {exc}"
            if args.format == "json":
                print(format_json_error(message))
            else:
                print(message, file=sys.stderr)
            return 2
        # BLOCK in the gallery is intentional and never used as an exit gate.
        return 0

    if args.command == "packet" and args.packet_command == "check":
        return _run_packet_check(args.markdown, args.format)
    if args.command == "packet" and args.packet_command == "verify":
        return _run_packet_verify(args.markdown, args.format)
    if args.command == "packet" and args.packet_command == "manifest":
        return _run_packet_manifest(args)
    if args.command == "packet" and args.packet_command == "audit":
        return _run_review_audit(args)

    if args.command == "receipts":
        if args.receipts_command == "inspect":
            return _run_receipts_inspect(
                args.contract,
                args.receipts,
                args.format,
            )
        raise AssertionError(f"Unhandled receipts command: {args.receipts_command}")

    if args.command == "reconcile":
        try:
            result = reconcile(args.directory)
        except (OSError, ValueError, TypeError, RecursionError, yaml.YAMLError) as exc:
            message = f"Input error: {exc}"
            if args.format == "json":
                print(format_json_error(message))
            else:
                print(message, file=sys.stderr)
            return 2
        if args.format == "json":
            print(json.dumps(result, indent=2, sort_keys=True))
        else:
            print(format_reconciliation(result))
        return int(args.fail_on_difference and any(g["findings"] for g in result["groups"]))

    if args.command in {"plan", "stress"}:
        build, render = (build_plan, format_plan) if args.command == "plan" else (stress, format_stress)
        try:
            result = build(load_contract(args.contract))
        except (OSError, ValueError, TypeError, RecursionError, yaml.YAMLError) as exc:
            message = f"Input error: {exc}"
            if args.format == "json":
                print(format_json_error(message))
            else:
                print(message, file=sys.stderr)
            return 2
        print(json.dumps(result, indent=2, sort_keys=True) if args.format == "json"
              else render(result))
        return 0

    if args.command == "trace":
        return _run_rule_trace(args.contract, args.format)

    if args.command == "graph":
        if args.graph_command == "prune":
            return run_prune_command(args)
        raise AssertionError(f"Unhandled graph command: {args.graph_command}")
    if args.command == "dag":
        return run_dag_command(args.dag_command, args.dag)

    if args.command == "contract":
        if args.contract_command == "diff":
            return _run_contract_diff(
                args.before, args.after, args.format, args.fail_on_change
            )
        raise AssertionError(f"Unhandled contract command: {args.contract_command}")
    if args.command == "handoff":
        return _run_chart_handoff(args.contract, args.warnings_as_errors)
    if args.command == "assumptions":
        return _run_assumptions(args)
    if args.command == "profile":
        if args.profile_command == "show":
            return _run_profile_show(args.profile, args.format)
        if args.profile_command == "diff":
            return _run_profile_diff(args.before, args.after, args.format)
        raise AssertionError(f"Unhandled profile command: {args.profile_command}")
    if args.command == "ledger":
        if args.ledger_command == "verify":
            return _run_ledger_verify(args.ledger)
        if args.ledger_command == "list":
            return _run_ledger_inspection(
                args.ledger,
                args.format,
                status=args.status,
            )
        if args.ledger_command == "show":
            return _run_ledger_inspection(
                args.ledger,
                args.format,
                claim_id=args.claim_id,
            )
        raise AssertionError(f"Unhandled ledger command: {args.ledger_command}")
    if args.command == "ui":
        if args.ui_command == "export":
            return _run_ui_export(
                args.ledger,
                args.graph,
                args.provenance,
                args.out,
            )
        raise AssertionError(f"Unhandled ui command: {args.ui_command}")
    if args.command == "report":
        return _run_report_verify(
            args.report,
            args.contract,
            args.profile_manifest,
        )

    try:
        contract = load_contract(args.contract)
        report = validate_contract(contract)
    except (FileNotFoundError, ValueError, TypeError) as exc:
        message = f"Input error: {exc}"
        if args.format == "json":
            # Machine-readable failures stay on stdout so a tool caller receives
            # exactly one JSON document even when the process exits non-zero.
            print(format_json_error(message))
        else:
            print(message, file=sys.stderr)
        return 2

    if args.format == "json":
        print(format_json(report))
    else:
        print(format_text(report))

    if report.verdict is Verdict.BLOCK:
        return 1
    if report.verdict is Verdict.REVIEW and args.warnings_as_errors:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
