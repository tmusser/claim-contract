"""Test the claim-implicit benchmark mechanics without running an agent."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
BENCH = ROOT / "benchmarks" / "claim-implicit"

spec = importlib.util.spec_from_file_location("claim_implicit_evaluator", BENCH / "evaluate.py")
assert spec and spec.loader
evaluator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluator)


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _input_paths() -> tuple[Path, ...]:
    return (
        BENCH / "cases.json",
        BENCH / "reference-proposals.json",
        BENCH / "protocol.json",
        BENCH / "baseline_prompt.txt",
        ROOT / "skills/claim-implicit/SKILL.md",
        BENCH / "output_contract.txt",
    )


def _synthetic_run(tmp_path: Path) -> tuple[Path, Path, Path]:
    cases_path, proposals_path, protocol_path, baseline_path, skill_path, output_contract_path = _input_paths()
    cases = _json(cases_path)["cases"]
    proposals = _json(proposals_path)["cases"]
    proposed = {item["case_id"]: item["targets"] for item in proposals}
    hashes = {
        "cases_sha256": _sha(cases_path),
        "protocol_sha256": _sha(protocol_path),
        "baseline_sha256": _sha(baseline_path),
        "skill_sha256": _sha(skill_path),
        "output_contract_sha256": _sha(output_contract_path),
    }
    gold = {
        "schema_version": "1.0",
        "type": evaluator.TYPE_GOLD,
        "cases_sha256": hashes["cases_sha256"],
        "reference_proposals_sha256": _sha(proposals_path),
        "status": "human_adjudicated",
        "locked_before_runs": True,
        "reviewers": ["synthetic-test-fixture-not-actual-reviewer"],
        "cases": [{"case_id": x["id"], "targets": proposed[x["id"]]} for x in cases],
    }
    gold_path = tmp_path / "synthetic-gold.json"
    gold_path.write_text(json.dumps(gold), encoding="utf-8")

    responses = []
    annotations = []
    for case in cases:
        ident = case["id"]
        for arm in evaluator.ARMS:
            targets = proposed[ident]
            candidates = [{
                "id": "IC-01",
                "family": targets[0]["family"],
                "proposition": targets[0]["proposition"],
                "trigger_locator": targets[0]["trigger_locator"],
                "if_false": "The proposed interpretation would weaken.",
                "check": targets[0]["suggested_check"],
                "suggested_choice": "TEST",
            }] if targets else []
            # Simulate a weaker baseline on one case; not actual model behavior.
            if ident == "W01" and arm == "strong_baseline":
                candidates = []
            responses.append({"case_id": ident, "arm": arm, "candidates": candidates})
            for candidate in candidates:
                annotations.append({
                    "model_family": "synthetic-family",
                    "case_id": ident,
                    "arm": arm,
                    "candidate_id": candidate["id"],
                    "response_sha256": evaluator._sha_json(candidates),
                    "matched_reference_id": targets[0]["reference_id"],
                    "supported": True, "actionable": True, "duplicate_of": None,
                    "annotator": "synthetic-test-fixture-not-actual-reviewer",
                    "note": None,
                })
    runs = {
        "schema_version": "1.0",
        "type": evaluator.TYPE_RUNS,
        **hashes,
        "model_families": [{
            "family": "synthetic-family",
            "model_id": "synthetic-test-only",
            "decoding_settings": {"temperature": 0},
            "responses": responses,
        }],
    }
    runs_path = tmp_path / "runs.json"
    runs_path.write_text(json.dumps(runs), encoding="utf-8")
    annotations_payload = {
        "schema_version": "1.0",
        "type": evaluator.TYPE_ANNOTATIONS,
        **hashes,
        "runs_sha256": _sha(runs_path),
        "annotations": annotations,
    }
    annotation_path = tmp_path / "annotations.json"
    annotation_path.write_text(json.dumps(annotations_payload), encoding="utf-8")
    return gold_path, runs_path, annotation_path


def _score(gold: Path, runs: Path, annotations: Path) -> dict:
    return evaluator.evaluate(*_input_paths(), gold, runs, annotations)


def test_case_mix_and_provisional_labels_are_explicit() -> None:
    cases = _json(BENCH / "cases.json")
    proposals = _json(BENCH / "reference-proposals.json")
    protocol = _json(BENCH / "protocol.json")
    assert cases["case_count"] == 24
    assert len(cases["cases"]) == 24
    assert len({c["id"] for c in cases["cases"]}) == 24
    assert {family: sum(c["family"] == family for c in cases["cases"])
            for family in ("warrant", "decision_bridge", "scope_transfer", "abstain")} == {
                "warrant": 6, "decision_bridge": 6,
                "scope_transfer": 6, "abstain": 6,
            }
    assert proposals["status"] == "author_proposed_unadjudicated"
    assert len(proposals["cases"]) == 24
    assert sum(not row["targets"] for row in proposals["cases"]) == 6
    assert protocol["status"] == {
        "human_reference_labels": "not_adjudicated",
        "agent_outputs": "not_run",
        "scores": "not_computed",
    }
    assert not (BENCH / "results").exists()


def test_perfect_synthetic_skill_vs_one_miss_baseline(tmp_path) -> None:
    paths = _synthetic_run(tmp_path)
    result = _score(*paths)
    assert result["scientific_validation"] is False
    assert result["automatic_adjudication"] is False
    assert len(result["cases"]) == 48
    skill = result["metrics"]["pooled"]["claim_implicit_skill"]
    baseline = result["metrics"]["pooled"]["strong_baseline"]
    assert skill["candidate_count"] == 18
    assert skill["reference_count"] == 18
    assert skill["precision"] == 1.0
    assert skill["recall"] == 1.0
    assert skill["correct_abstention_rate"] == 1.0
    assert skill["actionable_rate"] == 1.0
    assert baseline["candidate_count"] == 17
    assert baseline["precision"] == 1.0
    assert baseline["recall"] == pytest.approx(17 / 18)
    assert baseline["unsupported_rate"] == 0.0
    missed = [x for x in result["cases"] if x["case_id"] == "W01"
              and x["arm"] == "strong_baseline"][0]
    assert missed["fn"] == 1 and missed["tp"] == 0


def test_no_reference_adjudication_cannot_be_scored(tmp_path) -> None:
    gold, runs, ann = _synthetic_run(tmp_path)
    data = _json(gold)
    data["status"] = "author_proposed_unadjudicated"
    gold.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="human adjudication"):
        _score(gold, runs, ann)


def test_missing_paired_response_cannot_be_scored(tmp_path) -> None:
    gold, runs, ann = _synthetic_run(tmp_path)
    payload = _json(runs)
    payload["model_families"][0]["responses"].pop()
    runs.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="Incomplete paired run"):
        _score(gold, runs, ann)


def test_changed_prompt_binding_is_rejected(tmp_path) -> None:
    gold, runs, ann = _synthetic_run(tmp_path)
    payload = _json(runs)
    payload["skill_sha256"] = "f" * 64
    runs.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="skill_sha256"):
        _score(gold, runs, ann)


def test_raw_response_mutation_invalidates_annotations(tmp_path) -> None:
    gold, runs, ann = _synthetic_run(tmp_path)
    payload = _json(runs)
    response = next(x for x in payload["model_families"][0]["responses"]
                    if x["case_id"] == "W02" and x["arm"] == "claim_implicit_skill")
    response["candidates"][0]["proposition"] = "Different content"
    runs.write_text(json.dumps(payload), encoding="utf-8")
    annotations = _json(ann)
    annotations["runs_sha256"] = _sha(runs)
    ann.write_text(json.dumps(annotations), encoding="utf-8")
    with pytest.raises(ValueError, match="Response sha256 mismatch"):
        _score(gold, runs, ann)


def test_unmatched_candidate_is_false_positive_even_if_actionable(tmp_path) -> None:
    gold, runs, ann = _synthetic_run(tmp_path)
    payload = _json(runs)
    response = next(x for x in payload["model_families"][0]["responses"]
                    if x["case_id"] == "N01" and x["arm"] == "claim_implicit_skill")
    response["candidates"] = [{
        "id":"IC-01", "family":"WARRANT",
        "proposition":"Some hidden unknown exists.",
        "trigger_locator":"case:N01:claim",
        "if_false":"The narrative could be different.",
        "check":"Inspect something.", "suggested_choice":"TEST",
    }]
    runs.write_text(json.dumps(payload), encoding="utf-8")
    ann_payload = _json(ann)
    ann_payload["runs_sha256"] = _sha(runs)
    ann_payload["annotations"].append({
        "model_family":"synthetic-family","case_id":"N01",
        "arm":"claim_implicit_skill","candidate_id":"IC-01",
        "response_sha256":evaluator._sha_json(response["candidates"]),
        "matched_reference_id":None,"supported":False,"actionable":False,
        "duplicate_of":None,"annotator":"synthetic-test-fixture-not-actual-reviewer",
        "note":"Generic candidate with no material warrant",
    })
    ann.write_text(json.dumps(ann_payload), encoding="utf-8")
    result=_score(gold,runs,ann)
    skill=result["metrics"]["pooled"]["claim_implicit_skill"]
    assert skill["candidate_count"] == 19
    assert skill["matched_unique_reference_count"] == 18
    assert skill["precision"] == pytest.approx(18 / 19)
    assert skill["unsupported_count"] == 1
    assert skill["correct_abstention_rate"] == pytest.approx(5 / 6)


def test_duplicate_candidates_do_not_inflate_recall(tmp_path) -> None:
    gold, runs, ann = _synthetic_run(tmp_path)
    payload = _json(runs)
    response = next(x for x in payload["model_families"][0]["responses"]
                    if x["case_id"] == "W02" and x["arm"] == "claim_implicit_skill")
    duplicate = dict(response["candidates"][0], id="IC-02")
    response["candidates"].append(duplicate)
    runs.write_text(json.dumps(payload), encoding="utf-8")
    anns = _json(ann)
    anns["runs_sha256"] = _sha(runs)
    for item in anns["annotations"]:
        if item["case_id"] == "W02" and item["arm"] == "claim_implicit_skill":
            item["response_sha256"] = evaluator._sha_json(response["candidates"])
    original=next(item for item in anns["annotations"]
                  if item["case_id"] == "W02" and item["arm"] == "claim_implicit_skill")
    anns["annotations"].append(dict(
        original, candidate_id="IC-02", duplicate_of="IC-01",
    ))
    ann.write_text(json.dumps(anns), encoding="utf-8")
    result = _score(gold,runs,ann)
    metrics = result["metrics"]["pooled"]["claim_implicit_skill"]
    assert metrics["matched_unique_reference_count"] == 18
    assert metrics["duplicate_count"] == 1
    assert metrics["precision"] == pytest.approx(18/19)


def test_gold_case_coverage_and_matches_enforced(tmp_path) -> None:
    gold, runs, ann = _synthetic_run(tmp_path)
    payload = _json(gold)
    payload["cases"].pop()
    gold.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="Gold case coverage"):
        _score(gold,runs,ann)


def test_extra_annotation_and_invalid_match_rejected(tmp_path) -> None:
    gold,runs,ann = _synthetic_run(tmp_path)
    payload = _json(ann)
    payload["annotations"].append(dict(payload["annotations"][0]))
    ann.write_text(json.dumps(payload),encoding="utf-8")
    with pytest.raises(ValueError,match="Unknown/duplicate annotation candidate"):
        _score(gold,runs,ann)
    payload["annotations"].pop()
    payload["annotations"][0]["matched_reference_id"] = "NONEXISTENT"
    ann.write_text(json.dumps(payload),encoding="utf-8")
    with pytest.raises(ValueError,match="Unknown reference match"):
        _score(gold,runs,ann)


def test_cli_returns_error_for_missing_evidence(tmp_path, capsys) -> None:
    paths = list(_input_paths()) + [tmp_path / x for x in ("gold.json","runs.json","ann.json")]
    rc=evaluator.main([arg for name,path in zip(
        ("cases","proposals","protocol","baseline","skill","output-contract","gold","runs","annotations"),paths
    ) for arg in (f"--{name}", str(path))])
    assert rc == 2
    assert "Input error" in capsys.readouterr().err


def test_result_conforms_to_published_schema(tmp_path) -> None:
    import jsonschema

    gold, runs, annotations = _synthetic_run(tmp_path)
    result = _score(gold, runs, annotations)
    schema = _json(ROOT / "schemas/claim-implicit-benchmark-result-v1.schema.json")
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.validate(result, schema)


def test_incorrect_candidate_family_cannot_count_as_reference_match(tmp_path) -> None:
    gold, runs, annotations = _synthetic_run(tmp_path)
    payload = _json(runs)
    response = next(x for x in payload["model_families"][0]["responses"]
                    if x["case_id"] == "D01" and x["arm"] == "claim_implicit_skill")
    response["candidates"][0]["family"] = "WARRANT"
    runs.write_text(json.dumps(payload), encoding="utf-8")
    ann_payload = _json(annotations)
    ann_payload["runs_sha256"] = _sha(runs)
    for ann in ann_payload["annotations"]:
        if ann["case_id"] == "D01" and ann["arm"] == "claim_implicit_skill":
            ann["response_sha256"] = evaluator._sha_json(response["candidates"])
    annotations.write_text(json.dumps(ann_payload), encoding="utf-8")
    result = _score(gold, runs, annotations)
    row = next(x for x in result["cases"]
               if x["case_id"] == "D01" and x["arm"] == "claim_implicit_skill")
    assert row["tp"] == 0
    assert row["fp"] == 1
    assert row["fn"] == 1


def test_duplicate_source_case_ids_fail_closed(tmp_path) -> None:
    cases_file = tmp_path / "cases.json"
    cases = _json(BENCH / "cases.json")
    cases["cases"][1]["id"] = cases["cases"][0]["id"]
    cases_file.write_text(json.dumps(cases), encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate/missing case ID"):
        evaluator._cases(cases_file)
