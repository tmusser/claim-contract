import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from claim_contract.cli import main
from claim_contract.io import load_contract
from claim_contract.reconcile import reconcile
from claim_contract.validator import validate_contract

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/reconcile"


def write(directory, name, group="one", **updates):
    doc = load_contract(EXAMPLE / "dashboard.yaml")
    doc["reconciliation_id"] = group
    for path, value in updates.items():
        node = doc
        *fields, key = path.split(".")
        for field in fields:
            node = node[field]
        node[key] = value
    (directory / name).write_text(json.dumps(doc))


def test_two_ready_reports_disagree(capsys):
    assert main(["reconcile", str(EXAMPLE), "--json"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result == reconcile(EXAMPLE)
    schema = json.loads((ROOT / "schemas/reconciliation-v1.schema.json").read_text())
    report = json.loads((ROOT / "schemas/report-v1.schema.json").read_text())
    registry = Registry().with_resource(report["$id"], Resource.from_contents(report))
    Draft202012Validator(schema, registry=registry).validate(result)
    for name, report in result["reports"].items():
        assert report == validate_contract(load_contract(EXAMPLE / name)).to_dict()
        assert report["verdict"] == "READY"
    assert result["groups"][0]["findings"] == [{
        "kind": "difference", "path": "evidence.estimate.value",
        "values": {"dashboard.yaml": 0.27, "deck.yaml": 0.26},
    }]
    assert main(["reconcile", str(EXAMPLE), "--fail-on-difference"]) == 1
    assert "DIFFERENCE  evidence.estimate.value" in capsys.readouterr().out


def test_grouping_missing_and_multiple_differences(tmp_path):
    write(tmp_path, "a.json")
    changes = {"claim.metric.definition": "new", "claim.metric.denominator": "visits",
               "claim.population": "returning", "claim.time_window": "Q3",
               "evidence.estimate.value": 0}
    write(tmp_path, "b.yml", **changes)
    write(tmp_path, "c.yaml", **{"claim.metric.denominator": None})
    write(tmp_path, "d.json", group="other")
    first, second = reconcile(tmp_path)["groups"]
    assert first["files"] == ["a.json", "b.yml", "c.yaml"]
    assert {f["path"] for f in first["findings"] if f["kind"] == "difference"} == set(changes)
    assert [f["path"] for f in first["findings"] if f["kind"] == "missing"] == ["claim.metric.denominator"]
    assert second["findings"] == [{"kind": "unpaired"}]


def test_gate_is_independent_of_contract_verdict(tmp_path, capsys):
    for name in ("a.json", "b.json"):
        write(tmp_path, name, **{"evidence.sample_size": None})
    assert main(["reconcile", str(tmp_path), "--fail-on-difference"]) == 0
    assert "BLOCK" in capsys.readouterr().out


@pytest.mark.parametrize("raw", ["{}", "[", "reconciliation_id: ' '", "reconciliation_id: x\nevidence: {estimate: {value: true}}"])
def test_input_error(tmp_path, capsys, raw):
    (tmp_path / "bad.yaml").write_text(raw)
    assert main(["reconcile", str(tmp_path), "--json"]) == 2
    assert json.loads(capsys.readouterr().out)["type"] == "claim_contract.error"
