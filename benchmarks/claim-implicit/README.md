# Claim-implicit operator-utility benchmark

## Purpose

Bounded paired evaluation of the [optional claim-implicit skill](../../skills/claim-implicit/SKILL.md)
against a **strong baseline prompt**, not a generic “find assumptions” request.
The benchmark asks whether the specialized skill recovers more distinct,
material, source-anchored, inspectable implicit propositions while avoiding
unsupported candidates, duplication and quota-filling.

## Freeze first; do not score invented evidence

This PR freezes:

- `cases.json`: **24 authored synthetic cases**, balanced six each across
  warrant, decision bridge, explicit scope transfer and abstention;
- `reference-proposals.json`: author-suggested one-positive or zero-positive
  targets for human review, **not independently adjudicated ground truth**;
- `RUBRIC.md`: rules for an independent pre-run human reference adjudication
  and arm-blinded candidate annotation;
- `baseline_prompt.txt`, `output_contract.txt`, and `protocol.json`:
  the paired conditions and explicit output contract;
- `evaluate.py`: deterministic scorer with complete paired coverage and
  exact source, prompt, raw response, and annotation identities.

**No real model outputs, independent gold adjudication, or efficacy results are
present in this PR.** CI tests only scoring mechanics on separately generated
synthetic fixtures. The source cases and provisional references should not be
retroactively edited after model outcomes are observed.

## Paired conditions

Each response is generated in a fresh context with the same exact case JSON,
concrete model ID, decoding settings and `output_contract.txt`. Both arms are
asked to return the same structured candidate output.

- `strong_baseline`: use the full text of `baseline_prompt.txt`;
- `claim_implicit_skill`: use the exact contents of
  `../../skills/claim-implicit/SKILL.md` at the frozen run revision.

Record the selected skill file bytes and source commit; the scorer uses the
supplied `--skill` path and verifies its SHA-256 against the runs file.
Use the same model for both arms in each family. Prefer at least two
independent model families and randomized arm order, but the scorer supports a
single paired family so pilot results remain inspectable. No tool access,
reference proposals, gold labels, prior case outputs, or previous conversation
history should be visible to either arm. Run every case for both conditions;
no omissions are allowed. Capture the parsed JSON candidate arrays **verbatim**,
do not repair malformed outputs without recording the failure and its effect.

## Human reference file

An independent reviewer uses the rubric to produce a separate `gold.json`:

```json
{
  "schema_version": "1.0",
  "type": "claim_contract.claim_implicit_adjudicated_references",
  "cases_sha256": "<sha256 of cases.json>",
  "reference_proposals_sha256": "<sha256 of reference-proposals.json>",
  "status": "human_adjudicated",
  "locked_before_runs": true,
  "reviewers": ["human-reviewer-id"],
  "cases": [
    {
      "case_id": "W01",
      "targets": [
        {
          "reference_id": "W01-01",
          "family": "WARRANT",
          "proposition": "...",
          "trigger_locator": "case:W01:claim",
          "suggested_check": "..."
        }
      ]
    }
  ]
}
```

All 24 case IDs must appear, with zero or more targets (empty list for
an adjudicated abstention). The example is incomplete by design. Record the
independent annotation/reconciliation process separately: the scorer can
check declared reviewer metadata but **cannot prove reviewer independence or
that labels preceded model runs**. Use Git commit timestamps and an external
review log for that evidence.

## Model runs and annotation contract

Retain `runs.json` with the root keys:

`schema_version: "1.0"`, `type: "claim_contract.claim_implicit_runs"`,
`cases_sha256`, `protocol_sha256`, `baseline_sha256`,
`skill_sha256`, `output_contract_sha256`, and `model_families`.

Each family has `family`, `model_id`, `decoding_settings`, and exactly
48 `responses`: one `{"case_id":"W01","arm":"strong_baseline",
"candidates":[...]}` and one skill response for every case.
Candidate IDs must be `IC-01` through `IC-05` in order.

Retain `annotations.json` with
`schema_version: "1.0"`, `type:
"claim_contract.claim_implicit_annotations"`, the **same five SHA fields**
as the runs, `runs_sha256`, and a flat `annotations` list with one
record per generated candidate. See the rubric for candidate fields.
For an abstention output the annotations list has no entry for that cell.
The scorer rejects unmatched/duplicate annotations, unsupported gold IDs,
and a changed response digest.

## Score only after human review and paired runs

```bash
python benchmarks/claim-implicit/evaluate.py \
  --cases benchmarks/claim-implicit/cases.json \
  --proposals benchmarks/claim-implicit/reference-proposals.json \
  --protocol benchmarks/claim-implicit/protocol.json \
  --baseline benchmarks/claim-implicit/baseline_prompt.txt \
  --skill skills/claim-implicit/SKILL.md \
  --output-contract benchmarks/claim-implicit/output_contract.txt \
  --gold /path/to/independently-adjudicated-gold.json \
  --runs /path/to/recorded-runs.json \
  --annotations /path/to/human-annotations.json \
  --output /path/to/result.json
```

The output retains all SHA identities, pooled/per-model metrics, and **one
case/arm row for every response** with TP/FP/FN and candidate-level annotation
outcomes. It computes no hypothesis test, confidence interval, external
generalization or scientific/ledger validity verdict.

An optional human review of the false positives and missed targets should
precede any changes to the skill. Keep the frozen benchmark intact while
iterating on a held-out case set.
