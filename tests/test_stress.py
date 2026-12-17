import json
from copy import deepcopy
from io import StringIO
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from claim_contract.cli import main
from claim_contract.io import load_contract
from claim_contract.stress import stress
from claim_contract.validator import validate_contract

ROOT = Path(__file__).resolve().parents[1]
READY = ROOT / "src/claim_contract/demo_cases/ready.yaml"


def test_independent_replay_and_schema():
    contract = load_contract(READY)
    saved = deepcopy(contract)
    result = stress(contract)
    assert contract == saved
    assert stress(contract) == result
    assert result["baseline"] == validate_contract(saved).to_dict()
    schema = json.loads((ROOT / "schemas/stress-v1.schema.json").read_text())
    report = json.loads((ROOT / "schemas/report-v1.schema.json").read_text())
    registry = Registry().with_resource(report["$id"], Resource.from_contents(report))
    Draft202012Validator(schema, registry=registry).validate(result)
    cases = {case["removed"]: case for case in result["cases"]}
    assert len(cases) == len(result["cases"])
    assert cases["evidence.sample_size"]["report"]["verdict"] == "BLOCK"
    assert cases["evidence.checks.metric_definition_locked"]["report"]["verdict"] == "REVIEW"
    assert cases["evidence.uncertainty"]["added_findings"] == []
    assert "evidence.checks.treatment_assignment_validated" not in cases
    for path, case in cases.items():
        variant = deepcopy(saved)
        parent = variant
        *parts, key = path.split(".")
        for part in parts:
            parent = parent[part]
        del parent[key]
        assert case["report"] == validate_contract(variant).to_dict()


def test_block_still_shows_new_findings(capsys):
    path = ROOT / "examples/onboarding_conversion/contract.yaml"
    assert main(["stress", str(path)]) == 0
    output = capsys.readouterr().out
    assert "BLOCK" in output and "+ CC202 @ evidence.estimate.baseline_value" in output
    assert "scientific validation" in output
    assert main(["stress", str(path), "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == stress(load_contract(path))


@pytest.mark.parametrize("data", ["[", "[]", "profile: unknown"])
def test_invalid_input(data, monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", StringIO(data))
    assert main(["stress", "-", "--format", "json"]) == 2
    assert json.loads(capsys.readouterr().out)["type"] == "claim_contract.error"


def test_empty_evidence(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", StringIO("{}"))
    assert main(["stress", "-"]) == 0
    assert "No eligible evidence" in capsys.readouterr().out


def test_relative_comparison_zero_baseline_and_uncertainty():
    contract = load_contract(ROOT / "src/claim_contract/demo_cases/review.yaml")
    evidence = contract["evidence"]
    evidence["estimate"].update(scale="relative", baseline_value=0)
    evidence["uncertainty"] = {"method": "bootstrap"}
    cases = {c["removed"]: c for c in stress(contract)["cases"]}
    assert "CC202 @ evidence.estimate.baseline_value" in cases["evidence.estimate.baseline_value"]["added_findings"]
    assert "CC203 @ evidence.uncertainty" in cases["evidence.uncertainty"]["added_findings"]
