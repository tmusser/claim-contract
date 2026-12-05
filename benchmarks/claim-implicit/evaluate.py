"""Score paired implicit-claim candidate inventories against adjudicated human references.

This script does not query models, create reference labels, or adjudicate claims.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

FAMILIES = {"WARRANT", "DECISION_BRIDGE", "SCOPE_TRANSFER"}
ARMS = ("strong_baseline", "claim_implicit_skill")
CHOICES = {"TEST", "CLARIFY", "CAVEAT", "DEFER", "DISCARD"}
SHA_FIELDS = ("cases_sha256", "protocol_sha256", "baseline_sha256",
              "skill_sha256", "output_contract_sha256")
TYPE_GOLD = "claim_contract.claim_implicit_adjudicated_references"
TYPE_RUNS = "claim_contract.claim_implicit_runs"
TYPE_ANNOTATIONS = "claim_contract.claim_implicit_annotations"
SCOPE_NOTICE = (
    "Measures candidate retrieval and human-annotated operator utility on a frozen "
    "synthetic corpus. Results do not scientifically validate the underlying claims, "
    "prove cross-domain superiority, or automatically adjudicate any research claim."
)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _sha_json(value: object) -> str:
    return hashlib.sha256(json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")).hexdigest()


def _unique(pairs: list[tuple[str, Any]]) -> dict:
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError(f"Duplicate JSON field: {k}")
        result[k] = v
    return result


def _no_constant(value: str) -> None:
    raise ValueError(f"Invalid JSON constant: {value}")


def _read(path: Path) -> dict:
    try:
        payload = json.loads(
            path.read_text(encoding="utf-8"), object_pairs_hook=_unique,
            parse_constant=_no_constant,
        )
    except json.JSONDecodeError as exc:
        raise ValueError(f"Malformed JSON in {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"Root must be a JSON object: {path}")
    return payload


def _nonblank(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _cases(path: Path) -> dict[str, dict]:
    data = _read(path)
    records = data.get("cases")
    if data.get("type") != "claim_contract.claim_implicit_benchmark_cases" or (
        data.get("case_count") != 24
    ) or not isinstance(records, list) or len(records) != 24:
        raise ValueError("Expected the versioned 24-case claim-implicit corpus")
    indexed = {}
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("Case must be object")
        ident = record.get("id")
        if not _nonblank(ident) or ident in indexed:
            raise ValueError(f"Duplicate/missing case ID: {ident!r}")
        if record.get("family") not in ("warrant", "decision_bridge", "scope_transfer", "abstain"):
            raise ValueError(f"Unknown case family for {ident}")
        if not _nonblank(record.get("claim")) or not _nonblank(record.get("source_locator")):
            raise ValueError(f"Missing claim/locator for {ident}")
        indexed[ident] = record
    for family in ("warrant", "decision_bridge", "scope_transfer", "abstain"):
        if sum(case["family"] == family for case in indexed.values()) != 6:
            raise ValueError(f"Expected exactly six {family} cases")
    return indexed


def _gold(path: Path, cases: dict[str, dict], case_sha: str, proposals_sha: str) -> dict:
    data = _read(path)
    if data.get("type") != TYPE_GOLD or data.get("schema_version") != "1.0":
        raise ValueError("Unsupported human reference type/version")
    if data.get("cases_sha256") != case_sha or data.get("reference_proposals_sha256") != proposals_sha:
        raise ValueError("Human references are not bound to the supplied frozen case/proposal bytes")
    if data.get("status") != "human_adjudicated" or data.get("locked_before_runs") is not True:
        raise ValueError("Human references must declare human adjudication and pre-run lock")
    reviewers = data.get("reviewers")
    if not isinstance(reviewers, list) or not reviewers or not all(_nonblank(x) for x in reviewers):
        raise ValueError("References require at least one named human reviewer")
    records = data.get("cases")
    if not isinstance(records, list):
        raise ValueError("Human references require cases list")
    indexed = {}
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("Gold case must be object")
        ident, targets = record.get("case_id"), record.get("targets")
        if ident not in cases or ident in indexed or not isinstance(targets, list):
            raise ValueError(f"Duplicate/unknown/malformed gold case: {ident}")
        ids = set()
        for target in targets:
            if not isinstance(target, dict):
                raise ValueError(f"Gold target for {ident} must be object")
            target_id = target.get("reference_id")
            if (
                not _nonblank(target_id) or target_id in ids
                or target.get("family") not in FAMILIES
                or not _nonblank(target.get("proposition"))
                or not _nonblank(target.get("trigger_locator"))
                or not _nonblank(target.get("suggested_check"))
            ):
                raise ValueError(f"Invalid gold target for {ident}")
            ids.add(target_id)
        if cases[ident]["family"] == "abstain" and targets:
            # A reviewer may overturn an author's abstention proposal; this is
            # allowed, and the adjudication must supply the full target evidence.
            pass
        indexed[ident] = {item["reference_id"]: item for item in targets}
    if set(indexed) != set(cases):
        raise ValueError(f"Gold case coverage differs: missing={sorted(set(cases)-set(indexed))}")
    if not any(indexed.values()) or not any(not x for x in indexed.values()):
        raise ValueError("Gold labels must include both positive and zero-candidate cases")
    return indexed


def _candidate(value: object, ident: str, arm: str) -> str:
    if not isinstance(value, dict) or set(value) != {
        "id", "family", "proposition", "trigger_locator",
        "if_false", "check", "suggested_choice",
    }:
        raise ValueError(f"Malformed candidate in {ident}/{arm}")
    if (
        value.get("family") not in FAMILIES or value.get("suggested_choice") not in CHOICES
        or not all(_nonblank(value.get(k)) for k in (
            "id", "proposition", "trigger_locator", "if_false", "check"
        ))
    ):
        raise ValueError(f"Missing/unsupported candidate fields for {ident}/{arm}")
    return value["id"]


def _runs(path: Path, cases: dict[str, dict], expected_hashes: dict) -> tuple[dict, dict]:
    data = _read(path)
    if data.get("type") != TYPE_RUNS or data.get("schema_version") != "1.0":
        raise ValueError("Unsupported runs type/version")
    for key, digest in expected_hashes.items():
        if data.get(key) != digest:
            raise ValueError(f"Runs {key} does not match frozen source bytes")
    families = data.get("model_families")
    if not isinstance(families, list) or not families:
        raise ValueError("At least one paired model run is required")
    indexed, family_ids = {}, {}
    used_model_ids = set()
    for family in families:
        if not isinstance(family, dict):
            raise ValueError("Model family must be object")
        name, model_id = family.get("family"), family.get("model_id")
        if not _nonblank(name) or name in family_ids or not _nonblank(model_id):
            raise ValueError("Missing/duplicate model family or model_id")
        if model_id in used_model_ids:
            raise ValueError("Concrete model_id reused across model families")
        used_model_ids.add(model_id)
        if not isinstance(family.get("decoding_settings"), dict):
            raise ValueError("Model decoding_settings must be object")
        family_ids[name] = model_id
        responses = family.get("responses")
        if not isinstance(responses, list):
            raise ValueError("Model responses must be list")
        seen = set()
        for item in responses:
            if not isinstance(item, dict) or set(item) != {"case_id", "arm", "candidates"}:
                raise ValueError("Response must contain only case_id, arm, candidates")
            ident, arm, candidates = item["case_id"], item["arm"], item["candidates"]
            if ident not in cases or arm not in ARMS or (ident, arm) in seen:
                raise ValueError(f"Unknown/duplicate run cell: {name}/{ident}/{arm}")
            if not isinstance(candidates, list) or len(candidates) > 5:
                raise ValueError(f"Candidate list length must be 0-5 for {name}/{ident}/{arm}")
            candidate_ids = [_candidate(c, ident, arm) for c in candidates]
            if candidate_ids != [f"IC-{n:02d}" for n in range(1,len(candidate_ids)+1)]:
                raise ValueError(f"Candidate IDs must be IC-01..IC-05 in order for {name}/{ident}/{arm}")
            seen.add((ident, arm))
            indexed[(name, ident, arm)] = candidates
        expected = {(cid,arm) for cid in cases for arm in ARMS}
        if seen != expected:
            raise ValueError(
                f"Incomplete paired run {name}: missing={sorted(expected-seen)}"
            )
    return indexed, family_ids


def _annotations(path: Path, runs: dict, gold: dict, expected_hashes: dict, runs_sha: str) -> dict:
    data = _read(path)
    if data.get("type") != TYPE_ANNOTATIONS or data.get("schema_version") != "1.0":
        raise ValueError("Unsupported annotations type/version")
    if data.get("runs_sha256") != runs_sha:
        raise ValueError("Annotation runs SHA-256 does not match raw runs")
    for key, digest in expected_hashes.items():
        if data.get(key) != digest:
            raise ValueError(f"Annotation {key} does not match frozen inputs")
    records = data.get("annotations")
    if not isinstance(records, list):
        raise ValueError("annotations must be a list")
    indexed = {}
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("Annotation must be an object")
        key = (record.get("model_family"), record.get("case_id"), record.get("arm"))
        if key not in runs:
            raise ValueError(f"Unknown annotation cell {key!r}")
        candidate_id = record.get("candidate_id")
        candidates = runs[key]
        candidate_ids = [c["id"] for c in candidates]
        if candidate_id not in candidate_ids or key + (candidate_id,) in indexed:
            raise ValueError(f"Unknown/duplicate annotation candidate: {key}/{candidate_id}")
        if record.get("response_sha256") != _sha_json(candidates):
            raise ValueError(f"Response sha256 mismatch for {key}/{candidate_id}")
        matched = record.get("matched_reference_id")
        if matched is not None and matched not in gold[key[1]]:
            raise ValueError(f"Unknown reference match {matched!r} for {key}")
        if type(record.get("supported")) is not bool or type(record.get("actionable")) is not bool:
            raise ValueError(f"Annotation requires boolean supported/actionable for {key}")
        duplicate = record.get("duplicate_of")
        if duplicate is not None:
            if duplicate not in candidate_ids[:candidate_ids.index(candidate_id)]:
                raise ValueError(f"duplicate_of must name earlier candidate in {key}")
        if not _nonblank(record.get("annotator")):
            raise ValueError(f"Annotation must identify human annotator in {key}")
        note = record.get("note")
        if note is not None and not isinstance(note, str):
            raise ValueError("Annotation note must be string or null")
        indexed[key + (candidate_id,)] = record
    expected = {key + (candidate["id"],) for key, candidates in runs.items() for candidate in candidates}
    if set(indexed) != expected:
        raise ValueError(f"Incomplete candidate annotations: missing={sorted(expected-set(indexed))}")
    return indexed


def _group_metrics(cells: list[dict], case_count: int) -> dict:
    tp=sum(item["tp"] for item in cells)
    generated=sum(item["generated"] for item in cells)
    gold=sum(item["reference_count"] for item in cells)
    supported=sum(item["supported"] for item in cells)
    actionable=sum(item["actionable"] for item in cells)
    duplicate=sum(item["duplicate"] for item in cells)
    abstentions=[item for item in cells if item["reference_count"] == 0]
    return {
        "case_count": case_count,
        "reference_count": gold,
        "candidate_count": generated,
        "matched_unique_reference_count": tp,
        "precision": tp/generated if generated else None,
        "recall": tp/gold if gold else None,
        "f1": (2*tp/(generated+gold)) if generated+gold else None,
        "unsupported_count": generated-supported,
        "unsupported_rate": (generated-supported)/generated if generated else None,
        "actionable_count": actionable,
        "actionable_rate": actionable/generated if generated else None,
        "duplicate_count": duplicate,
        "duplicate_rate": duplicate/generated if generated else None,
        "zero_reference_case_count": len(abstentions),
        "correct_abstention_count": sum(item["generated"] == 0 for item in abstentions),
        "correct_abstention_rate": sum(item["generated"] == 0 for item in abstentions)/len(abstentions) if abstentions else None,
    }


def evaluate(
    cases_path: Path, proposals_path: Path, protocol_path: Path,
    baseline_path: Path, skill_path: Path, output_contract_path: Path,
    gold_path: Path, runs_path: Path, annotations_path: Path,
) -> dict[str, Any]:
    cases = _cases(cases_path)
    protocol = _read(protocol_path)
    if (
        protocol.get("type") != "claim_contract.claim_implicit_benchmark_protocol"
        or protocol.get("case_count") != len(cases)
        or protocol.get("arms") != list(ARMS)
    ):
        raise ValueError("Unsupported benchmark protocol")
    proposals = _read(proposals_path)
    if proposals.get("type") != "claim_contract.claim_implicit_reference_proposals" or (
        proposals.get("status") != "author_proposed_unadjudicated"
    ):
        raise ValueError("Expected author-proposed, not adjudicated reference proposals")
    reference_sha = _sha(proposals_path)
    hashes = {
        "cases_sha256": _sha(cases_path),
        "protocol_sha256": _sha(protocol_path),
        "baseline_sha256": _sha(baseline_path),
        "skill_sha256": _sha(skill_path),
        "output_contract_sha256": _sha(output_contract_path),
    }
    gold = _gold(gold_path,cases,hashes["cases_sha256"],reference_sha)
    runs, family_ids = _runs(runs_path,cases,hashes)
    annotations = _annotations(
        annotations_path,runs,gold,hashes,_sha(runs_path)
    )
    rows=[]
    for (family,ident,arm), candidates in sorted(runs.items()):
        found=set()
        tp=0
        supported=0
        actionable=0
        duplicates=0
        annotated=[]
        for candidate in candidates:
            cid=candidate["id"]
            ann=annotations[(family,ident,arm,cid)]
            ref=ann["matched_reference_id"]
            valid=bool(ref and ann["supported"] and ann["duplicate_of"] is None and ref not in found and candidate["family"] == gold[ident][ref]["family"])
            if valid:
                found.add(ref)
                tp+=1
            supported+=int(ann["supported"])
            actionable+=int(ann["actionable"])
            duplicates+=int(ann["duplicate_of"] is not None or (ref is not None and ref in found and not valid and ann["supported"]))
            annotated.append({
                "candidate_id":cid,"matched_reference_id":ref,
                "supported":ann["supported"],"actionable":ann["actionable"],
                "duplicate_of":ann["duplicate_of"],"counts_as_true_positive":valid,
            })
        rows.append({
            "model_family":family,"case_id":ident,"case_family":cases[ident]["family"],"arm":arm,
            "reference_count":len(gold[ident]),"generated":len(candidates),
            "tp":tp,"fp":len(candidates)-tp,"fn":len(gold[ident])-tp,
            "supported":supported,"actionable":actionable,"duplicate":duplicates,
            "candidates":annotated,
        })
    metrics={}
    for family in family_ids:
        per_arm={}
        for arm in ARMS:
            selected=[x for x in rows if x["model_family"]==family and x["arm"]==arm]
            per_arm[arm]=_group_metrics(selected,len(cases))
        metrics[family]={"model_id":family_ids[family],"arms":per_arm}
    pooled={}
    for arm in ARMS:
        selected=[x for x in rows if x["arm"]==arm]
        pooled[arm]=_group_metrics(selected,len(cases)*len(family_ids))
    return {
        "schema_version":"1.0","type":"claim_contract.claim_implicit_benchmark_result",
        "scientific_validation":False,"automatic_adjudication":False,
        "scope_notice":SCOPE_NOTICE,"benchmark":{
            **hashes,"reference_proposals_sha256":reference_sha,
            "gold_sha256":_sha(gold_path),"runs_sha256":_sha(runs_path),
            "annotations_sha256":_sha(annotations_path),
            "case_count":len(cases),"model_family_count":len(family_ids),
        },"metrics":{"pooled":pooled,"families":metrics},
        "cases":rows,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score paired, manually annotated implicit-claim inventories.")
    for name in ("cases", "proposals", "protocol", "baseline", "skill", "output-contract", "gold", "runs", "annotations"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        result = evaluate(
            args.cases,args.proposals,args.protocol,args.baseline,args.skill,
            args.output_contract,args.gold,args.runs,args.annotations,
        )
    except (OSError, ValueError, TypeError, RecursionError) as exc:
        print(f"Input error: {exc}",file=sys.stderr)
        return 2
    rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(rendered,encoding="utf-8")
    else:
        print(rendered,end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
