"""Read-only cross-card assumptions hygiene, not scientific adjudication."""

import json
from pathlib import Path

import pytest
import yaml

from claim_contract.cli import main
from claim_contract.io import load_contract
from claim_contract.validator import validate_contract

ROOT = Path(__file__).parents[1]
SOURCE = ROOT / "examples/assumptions_ledger"


@pytest.fixture
def inputs(tmp_path):
    ledger = tmp_path / "ledger.yaml"
    contract = tmp_path / "contract.yaml"
    ledger.write_bytes((SOURCE / "ledger.yaml").read_bytes())
    contract.write_bytes((SOURCE / "contract.yaml").read_bytes())
    return ledger, contract


def rewrite(path, update):
    obj = yaml.safe_load(path.read_text(encoding="utf-8"))
    update(obj)
    path.write_text(yaml.safe_dump(obj, sort_keys=False), encoding="utf-8")


def run(capsys, inputs, *options):
    ledger, contract = inputs
    code = main([
        "assumptions", "audit", str(ledger), "--contract", str(contract),
        "--json", *options,
    ])
    return code, json.loads(capsys.readouterr().out)


def codes(result):
    return {f["code"] for f in result["findings"]}


def test_example_clean_read_only_and_same_verdict(inputs, capsys):
    before = [p.read_bytes() for p in inputs]
    original = validate_contract(load_contract(inputs[1])).verdict
    code, data = run(capsys, inputs)
    assert code == 0 and data["passed"] is True
    assert data["binding"]["status"] == "MATCH"
    assert data["counts"] == {
        "assumptions_checked": 2, "local_supersession_edges": 0,
        "findings": {"ERROR": 0, "WARN": 0, "INFO": 0},
    }
    assert data["scientific_validation"] is False
    assert data["changes_validation_verdict"] is False
    assert [p.read_bytes() for p in inputs] == before
    assert validate_contract(load_contract(inputs[1])).verdict == original


def test_self_predecessor_error(inputs, capsys):
    rewrite(inputs[0], lambda x: x["assumptions"][0].update(supersedes="continuity_at_cutoff"))
    code, data = run(capsys, inputs)
    assert code == 1 and codes(data) == {"SELF_SUPERSESSION"}


def test_external_history_does_not_fail(inputs, capsys):
    rewrite(inputs[0], lambda x: x["assumptions"][0].update(
        supersedes="retained_in_prior_ledger",
    ))
    code, data = run(capsys, inputs, "--warnings-as-errors")
    assert code == 0 and data["passed"] is True
    assert codes(data) == {"EXTERNAL_PREDECESSOR"}
    assert data["findings"][0]["severity"] == "INFO"


def test_unretired_local_previous_warns_and_optional_gate(inputs, capsys):
    rewrite(inputs[0], lambda x: x["assumptions"][1].update(
        supersedes="continuity_at_cutoff",
    ))
    code, data = run(capsys, inputs)
    assert code == 0
    assert codes(data) == {"PREDECESSOR_NOT_RETIRED"}
    assert data["counts"]["local_supersession_edges"] == 1
    code, data = run(capsys, inputs, "--warnings-as-errors")
    assert code == 1 and data["counts"]["findings"]["WARN"] == 1


def test_cycle_is_error_and_reported_once(inputs, capsys):
    def change(x):
        a, b = x["assumptions"]
        a["supersedes"] = b["id"]
        b["supersedes"] = a["id"]
    rewrite(inputs[0], change)
    code, data = run(capsys, inputs)
    assert code == 1
    assert sum(f["code"] == "SUPERSESSION_CYCLE" for f in data["findings"]) == 1


def test_predecessor_creation_must_precede_successor(inputs, capsys):
    def change(x):
        x["assumptions"][1]["supersedes"] = "continuity_at_cutoff"
        x["assumptions"][1]["provenance"]["recorded_at"] = "2025-01-01T00:00:00Z"
    rewrite(inputs[0], change)
    code, data = run(capsys, inputs)
    assert code == 1 and "SUCCESSOR_PREDATES_PREDECESSOR" in codes(data)


@pytest.mark.parametrize("where,key", [
    ("review", "reviewed_at"),
    ("challenge", "challenged_at"),
])
def test_out_of_order_lifecycle_is_error(inputs, capsys, where, key):
    card_idx = 0 if where == "review" else 1
    rewrite(inputs[0], lambda x: x["assumptions"][card_idx][where].update(
        {key: "2025-01-01T00:00:00Z"},
    ))
    code, data = run(capsys, inputs)
    assert code == 1 and "LIFECYCLE_TIME_ORDER" in codes(data)


def test_retirement_before_recorded_creation(inputs, capsys):
    def change(x):
        card = x["assumptions"][0]
        card["status"] = "RETIRED"
        card["retirement"] = {
            "retired_at": "2025-01-01T00:00:00Z",
            "retired_by": "reviewer", "reason": "Superseded",
        }
    rewrite(inputs[0], change)
    code, data = run(capsys, inputs)
    assert code == 1 and "LIFECYCLE_TIME_ORDER" in codes(data)


@pytest.mark.parametrize("alias", ["continuity", "continuity_at_cutoff"])
def test_ambiguous_alias_warns(inputs, capsys, alias):
    rewrite(inputs[0], lambda x: x["assumptions"][1]["aliases"].append(alias))
    code, data = run(capsys, inputs)
    assert code == 0 and "AMBIGUOUS_ALIAS" in codes(data)
    assert data["counts"]["findings"]["WARN"] >= 1


def test_multiple_successors_warn(inputs, capsys):
    def change(x):
        a, b = x["assumptions"]
        b["supersedes"] = a["id"]
        clone = json.loads(json.dumps(b))
        clone["id"] = "another_successor"
        clone["aliases"] = []
        x["assumptions"].append(clone)
    rewrite(inputs[0], change)
    code, data = run(capsys, inputs)
    assert code == 0 and "BRANCHED_SUPERSESSION" in codes(data)
    assert data["counts"]["local_supersession_edges"] == 2


def test_retired_predecessor_is_clean_even_under_strict_gate(inputs, capsys):
    def change(x):
        a, b = x["assumptions"]
        a["status"] = "RETIRED"
        a["retirement"] = {
            "retired_at": "2026-09-11T00:00:00Z",
            "retired_by": "reviewer", "reason": "Superseded",
        }
        b["supersedes"] = a["id"]
    rewrite(inputs[0], change)
    code, data = run(capsys, inputs, "--warnings-as-errors")
    assert code == 0 and data["findings"] == []


def test_binding_drift_is_also_gate_failure(inputs, capsys):
    rewrite(inputs[1], lambda x: x["evidence"].update(sample_size=9000))
    code, data = run(capsys, inputs)
    assert code == 1
    assert data["binding"]["status"] == "MISMATCH"
    assert data["counts"]["findings"]["ERROR"] == 0


def test_malformed_input_returns_bounded_error(inputs, capsys):
    inputs[0].write_text("not: a ledger\n", encoding="utf-8")
    code, data = run(capsys, inputs)
    assert code == 2
    assert data["type"] == "claim_contract.assumptions_lifecycle_audit"
    assert data["scientific_validation"] is False
    assert "Input error" in data["error"]["message"]


def test_published_result_schema_success_failure_and_error(inputs, capsys):
    from jsonschema import Draft202012Validator

    schema = json.loads(
        (ROOT / "schemas/assumptions-lifecycle-audit-v1.schema.json").read_text(
            encoding="utf-8",
        )
    )
    Draft202012Validator.check_schema(schema)
    validate = Draft202012Validator(schema).validate
    code, result = run(capsys, inputs)
    assert code == 0
    validate(result)
    rewrite(inputs[0], lambda x: x["assumptions"][0].update(
        supersedes="continuity_at_cutoff",
    ))
    code, result = run(capsys, inputs)
    assert code == 1
    validate(result)
    inputs[0].write_text("bad", encoding="utf-8")
    code, result = run(capsys, inputs)
    assert code == 2
    validate(result)


def test_text_lists_codes_without_verdicts(inputs, capsys):
    rewrite(inputs[0], lambda x: x["assumptions"][0].update(
        supersedes="continuity_at_cutoff",
    ))
    code = main(["assumptions", "audit", str(inputs[0]), "--contract", str(inputs[1])])
    assert code == 1
    output = capsys.readouterr().out
    assert "Audit: FAIL" in output and "SELF_SUPERSESSION" in output
    assert "not assumption truth" in output
