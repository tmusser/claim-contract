"""Read-only assumptions-ledger lookup and binding verification regression tests."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path

import pytest
import yaml

from claim_contract.binding import build_contract_binding
from claim_contract.cli import main
from claim_contract.io import load_contract
from claim_contract.profiles import get_profile_manifest


ROOT = Path(__file__).parents[1]
SOURCE = ROOT / "examples" / "assumptions_ledger"
SOURCE_LEDGER = SOURCE / "ledger.yaml"
SOURCE_CONTRACT = SOURCE / "contract.yaml"


@pytest.fixture
def fixture(tmp_path):
    ledger = tmp_path / "ledger.yaml"
    contract = tmp_path / "contract.yaml"
    ledger.write_bytes(SOURCE_LEDGER.read_bytes())
    contract.write_bytes(SOURCE_CONTRACT.read_bytes())
    return ledger, contract


def _run(capsys, action, ledger, contract, *extra):
    args = ["assumptions", action, str(ledger)]
    if action == "show":
        args.append(extra[0])
        extra = extra[1:]
    args += ["--contract", str(contract), "--json", *extra]
    code = main(args)
    return code, json.loads(capsys.readouterr().out)


def _rewrite_yaml(path, change):
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    change(value)
    path.write_text(yaml.safe_dump(value, sort_keys=False), encoding="utf-8")


def test_example_inspection_preserves_exact_status_and_cards(fixture, capsys):
    ledger, contract = fixture
    before = (ledger.read_bytes(), contract.read_bytes())
    code, payload = _run(capsys, "list", ledger, contract)
    assert code == 0
    assert payload["type"] == "claim_contract.assumptions_inspection"
    assert payload["binding"]["status"] == "MATCH"
    assert payload["binding"]["mismatches"] == []
    assert all(check["status"] == "MATCH" for check in payload["binding"]["checks"].values())
    assert payload["binding"]["profile_source"] == "installed"
    assert payload["counts"] == {
        "total": 2,
        "selected": 2,
        "by_status": {"OPEN": 0, "REVIEWED": 1, "CHALLENGED": 1, "RETIRED": 0},
    }
    assert [item["id"] for item in payload["assumptions"]] == [
        "continuity_at_cutoff", "no_precise_cutoff_manipulation",
    ]
    assert payload["assumptions"][0]["review"]["reviewed_by"] == "synthetic-example-reviewer"
    assert payload["assumptions"][1]["challenge"]["evidence_refs"]
    assert payload["scientific_validation"] is False
    assert payload["automatic_adjudication"] is False
    assert payload["mutates_contract"] is False
    assert payload["changes_validation_verdict"] is False
    assert (ledger.read_bytes(), contract.read_bytes()) == before


def test_list_filter_and_exact_show(fixture, capsys):
    ledger, contract = fixture
    code, payload = _run(capsys, "list", ledger, contract, "--status", "CHALLENGED")
    assert code == 0
    assert payload["counts"]["total"] == 2
    assert payload["counts"]["selected"] == 1
    assert [item["id"] for item in payload["assumptions"]] == [
        "no_precise_cutoff_manipulation",
    ]
    assert payload["assumptions"][0]["challenge"]["reason"].startswith("Local bunching")
    code, payload = _run(
        capsys, "show", ledger, contract, "continuity_at_cutoff",
    )
    assert code == 0
    assert payload["counts"]["selected"] == 1
    assert payload["assumptions"][0]["category"] == "identifying"
    assert payload["assumptions"][0]["invalidation_trigger"]
    code, payload = _run(capsys, "list", ledger, contract, "--status", "OPEN")
    assert code == 0
    assert payload["counts"]["selected"] == 0
    assert payload["assumptions"] == []


def test_verify_match_and_no_cards(fixture, capsys):
    ledger, contract = fixture
    code, payload = _run(capsys, "verify", ledger, contract)
    assert code == 0
    assert payload["binding"]["status"] == "MATCH"
    assert payload["assumptions"] == []
    assert payload["counts"]["total"] == 2


def test_contract_drift_fails_verify_even_when_claim_text_unchanged(fixture, capsys):
    ledger, contract = fixture
    _rewrite_yaml(contract, lambda value: value["evidence"].update(sample_size=6412))
    code, listed = _run(capsys, "list", ledger, contract)
    assert code == 0  # inspection works but reports the mismatch
    assert listed["binding"]["status"] == "MISMATCH"
    assert listed["binding"]["mismatches"] == ["contract_sha256"]
    code, checked = _run(capsys, "verify", ledger, contract)
    assert code == 1
    assert checked["binding"]["checks"]["contract_sha256"]["status"] == "MISMATCH"
    assert checked["binding"]["checks"]["claim_text"]["status"] == "MATCH"


def test_verbatim_claim_and_contract_version_drift_reported(fixture, capsys):
    ledger, contract = fixture
    def change(value):
        value["version"] = "0.2"
        value["claim"]["text"] = "A different proposed effect."
    _rewrite_yaml(contract, change)
    code, payload = _run(capsys, "verify", ledger, contract)
    assert code == 1
    assert {"contract_sha256", "contract_version", "claim_text"} <= set(
        payload["binding"]["mismatches"]
    )


def test_profile_manifest_semantic_drift_and_historical_snapshot(fixture, tmp_path, capsys):
    ledger, contract = fixture
    manifest = get_profile_manifest("minimum-v0.1").to_dict()
    saved = tmp_path / "frozen-profile.json"
    manifest["tool"]["version"] = "historical-build"
    saved.write_text(json.dumps(manifest), encoding="utf-8")
    code, payload = _run(
        capsys, "verify", ledger, contract, "--profile-manifest", str(saved),
    )
    assert code == 0
    assert payload["binding"]["profile_source"] == "supplied"
    # Rule metadata is part of semantic profile identity. Changing the manifest
    # must not silently rebind an existing assumptions ledger.
    manifest["rules"][0]["known_boundary"] += " semantically different"
    saved.write_text(json.dumps(manifest), encoding="utf-8")
    code, payload = _run(
        capsys, "verify", ledger, contract, "--profile-manifest", str(saved),
    )
    assert code == 1
    assert payload["binding"]["mismatches"] == ["profile_manifest_sha256"]
    assert payload["binding"]["checks"]["contract_sha256"]["status"] == "MATCH"


def test_saved_manifest_profile_name_mismatch_is_visible(fixture, tmp_path, capsys):
    ledger, contract = fixture
    manifest = get_profile_manifest("minimum-v0.1").to_dict()
    manifest["profile"]["name"] = "different-profile"
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    code, payload = _run(
        capsys, "verify", ledger, contract, "--profile-manifest", str(path),
    )
    assert code == 1
    assert "manifest_profile" in payload["binding"]["mismatches"]


def test_invalid_and_duplicate_ids_are_input_errors(fixture, capsys):
    ledger, contract = fixture
    code, payload = _run(capsys, "show", ledger, contract, "not_present")
    assert code == 2
    assert "Unknown assumption ID" in payload["error"]["message"]
    _rewrite_yaml(ledger, lambda value: value["assumptions"][1].update(
        id=value["assumptions"][0]["id"],
    ))
    code, payload = _run(capsys, "list", ledger, contract)
    assert code == 2
    assert "duplicate assumption ID" in payload["error"]["message"]


def test_invalid_lifecycle_fails_closed_without_mutation(fixture, capsys):
    ledger, contract = fixture
    _rewrite_yaml(ledger, lambda value: value["assumptions"][0].update(
        status="OPEN",
    ))
    before = ledger.read_bytes()
    code, payload = _run(capsys, "list", ledger, contract)
    assert code == 2
    assert "OPEN cannot have lifecycle event" in payload["error"]["message"]
    assert ledger.read_bytes() == before


def test_invalid_binding_format_is_input_error_not_mismatch(fixture, capsys):
    ledger, contract = fixture
    _rewrite_yaml(
        ledger,
        lambda value: value["contract"]["input_binding"].update(
            contract_sha256="bad",
        ),
    )
    code, payload = _run(capsys, "verify", ledger, contract)
    assert code == 2
    assert "contract_sha256 must be 64" in payload["error"]["message"]


def test_json_input_and_duplicate_keys(fixture, tmp_path, capsys):
    ledger, contract = fixture
    path = tmp_path / "ledger.json"
    path.write_text(json.dumps(yaml.safe_load(ledger.read_text(encoding="utf-8"))), encoding="utf-8")
    code, payload = _run(capsys, "verify", path, contract)
    assert code == 0
    assert payload["binding"]["status"] == "MATCH"
    path.write_text('{"schema_version":"1.0","schema_version":"1.0"}', encoding="utf-8")
    code, payload = _run(capsys, "verify", path, contract)
    assert code == 2
    assert "Duplicate assumptions ledger key" in payload["error"]["message"]


def test_yaml_duplicate_key_is_rejected(fixture, capsys):
    ledger, contract = fixture
    ledger.write_text(
        ledger.read_text(encoding="utf-8") + "\nschema_version: '1.0'\n",
        encoding="utf-8",
    )
    code, payload = _run(capsys, "verify", ledger, contract)
    assert code == 2
    assert "Duplicate assumptions ledger key" in payload["error"]["message"]


def test_retired_card_preserved_as_recorded(fixture, capsys):
    ledger, contract = fixture
    def retire(value):
        card = value["assumptions"][0]
        card["status"] = "RETIRED"
        card["retirement"] = {
            "retired_at": "2026-10-01T00:00:00Z",
            "retired_by": "synthetic-example-reviewer",
            "reason": "Assumption replaced by a new study version.",
        }
    _rewrite_yaml(ledger, retire)
    code, payload = _run(capsys, "list", ledger, contract, "--status", "RETIRED")
    assert code == 0
    assert payload["counts"]["selected"] == 1
    assert payload["assumptions"][0]["retirement"]["reason"]
    assert payload["binding"]["status"] == "MATCH"


def test_missing_file_and_unknown_profile_are_input_errors(fixture, capsys):
    ledger, contract = fixture
    code, payload = _run(capsys, "verify", ledger.with_name("missing.yaml"), contract)
    assert code == 2
    assert "Input error" in payload["error"]["message"]
    _rewrite_yaml(contract, lambda value: value.update(profile="unknown-profile"))
    code, payload = _run(capsys, "verify", ledger, contract)
    assert code == 2
    assert "unknown-profile" in payload["error"]["message"]


def test_text_output_mentions_boundary_binding_and_challenge(fixture, capsys):
    ledger, contract = fixture
    code = main(["assumptions", "list", str(ledger), "--contract", str(contract)])
    assert code == 0
    output = capsys.readouterr().out
    assert "Binding: MATCH" in output
    assert "no_precise_cutoff_manipulation [CHALLENGED" in output
    assert "does not prove any assumption true" in output


def test_inspection_response_and_error_match_published_schema(fixture, capsys):
    from jsonschema import Draft202012Validator

    schema_path = ROOT / "schemas" / "assumptions-inspection-v1.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    ledger, contract = fixture

    for action in ("list", "verify"):
        code, payload = _run(capsys, action, ledger, contract)
        assert code == 0
        validator.validate(payload)

    code, payload = _run(capsys, "show", ledger, contract, "not_present")
    assert code == 2
    validator.validate(payload)


def test_complete_ledger_does_not_rewrite_verdict(fixture, capsys):
    from claim_contract.validator import validate_contract
    ledger, contract = fixture
    original_verdict = validate_contract(load_contract(contract)).verdict
    assert _run(capsys, "verify", ledger, contract)[0] == 0
    assert _run(capsys, "list", ledger, contract, "--status", "CHALLENGED")[0] == 0
    assert validate_contract(load_contract(contract)).verdict == original_verdict
    assert original_verdict.value == "REVIEW"
