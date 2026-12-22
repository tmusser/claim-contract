# claim-contract

[![CI](https://github.com/tmusser/claim-contract/actions/workflows/ci.yml/badge.svg)](https://github.com/tmusser/claim-contract/actions/workflows/ci.yml)

A deterministic Python harness for checking whether **declared evidence** meets a **declared minimum contract** for an analytical claim.

> [!IMPORTANT]
> A `READY` verdict is **not scientific validation**. It does not mean a claim is true, causal, reproducible, unbiased, or suitable for a decision. It means only that the submitted fields satisfied the implemented rules in the selected contract profile.

`claim-contract` is designed for analysts, data scientists, and AI agents that need a narrow pre-publication gate between analytical evidence and claim language.

```text
analysis output + proposed claim
              ↓
        claim-contract
              ↓
 READY / REVIEW / BLOCK + explicit findings
              ↓
       human analytical judgment
```

## Read this first: what this is not

`claim-contract` is not:

- a scientist, statistician, analyst, or peer reviewer;
- a substitute for domain expertise or human judgment;
- proof that the submitted data, code, model, or design is correct;
- an automatic causal-inference engine;
- a hypothesis generator or open-ended EDA tool;
- a model-selection or statistical-test recommender;
- a truth detector;
- a guarantee that a claim is useful, important, ethical, or decision-worthy.

The harness only evaluates the information it receives. A complete YAML file can still describe bad analysis. Incorrect declarations can produce a mechanically clean result.

See [LIMITATIONS.md](LIMITATIONS.md) before using a verdict in an automated workflow.

## Try it in 30 seconds

Install the CLI and run a complete **READY → REVIEW → BLOCK** gallery—no
checkout, configuration, account, or API key needed:

```bash
python -m pip install "git+https://github.com/tmusser/claim-contract.git"
claim-contract demo
```

The command runs the **real validator** on three explicitly fictional contracts,
shows the rule findings and next actions, and exits successfully even when its
illustrative BLOCK appears. Explore one case, share Markdown, or export the
editable YAML:

```bash
claim-contract demo --case block --format markdown
claim-contract demo --export ./my-demo-contracts
```

This is an onboarding illustration, **not a scientific validity test**.
See the [demo walkthrough](docs/DEMO.md).

### Which evidence changes the verdict?

```bash
claim-contract demo --export stress-examples
claim-contract stress stress-examples/ready.yaml
claim-contract stress stress-examples/ready.yaml --json
```

The descriptive example starts at READY under `minimum-v0.1`. Each row below starts over with the original contract.

| Remove | Verdict | New finding |
| --- | --- | --- |
| Sample size | BLOCK | CC001 |
| Metric definition lock | REVIEW | CC101 |
| Uncertainty | READY | None for this descriptive claim |

`stress` reruns the validator on independent in-memory copies. It keeps the claim, design and profile fixed.
It tries populated baseline values, uncertainty, sample size, provenance source, multiplicity adjustment and rationale, caveats, and affirmative checks for metric definition, missingness, composition, assignment, identifying assumptions and multiple comparisons.
It skips absent, null or empty fields and checks that are already false.

The text shows findings added (+) or removed (-) by rule ID and path, even when the verdict stays BLOCK.
The [stress JSON](schemas/stress-v1.schema.json) includes the full original report and each simulated report bound to its own input.
An unchanged result only describes the implemented checks. This exercise cannot establish scientific robustness or detect interactions between simultaneous omissions.

Pass `-` for stdin. Inspection exits 0 on success, including REVIEW and BLOCK, and 2 for input errors. Use `validate` for CI gating.

### Do the dashboard and the deck agree?

Both [example contracts](examples/reconcile/) meet the declared minimum contract. The dashboard reports 27% activation and the deck reports 26%.

```bash
claim-contract reconcile examples/reconcile
claim-contract reconcile examples/reconcile --json
```

```text
DIFFERENCE  evidence.estimate.value
  dashboard.yaml  0.27
  deck.yaml  0.26
```

Give each contract a top-level string such as `reconciliation_id: q2-activation`.
Reuse an ID only for reports intended to describe the same result. Run the command on a directory of contracts.
It reads immediate YAML and JSON files in filename order. Keep generated JSON reports outside that directory.
An absent ID is an input error. A lone ID is reported as unpaired.

Within each group, reconciliation compares metric name, unit, definition, population, and time window.
It also compares optional `claim.metric.denominator` text, comparison groups, estimate scale, baseline value and estimate value when declared.
Declare the denominator explicitly for rates. The tool cannot infer one from prose or sample size.
Missing required fields, partially declared optional fields and estimates without scales are flagged.
Text comparisons are exact and numeric comparisons use parsed values without rounding or unit conversion.
Check scope and scale before interpreting a numeric difference. The tool cannot determine which source is correct.

The [JSON output](schemas/reconciliation-v1.schema.json) retains each complete validation report alongside the group findings.
Inspection exits 0 on success and 2 on input errors. Add `--fail-on-difference` to exit 1 for any group finding, including missing fields and unpaired contracts.
Use `validate` separately to gate individual verdicts. Matching declarations can still share the same error.

### What evidence should I ask for next?

```bash
claim-contract plan examples/onboarding_conversion/contract.yaml
claim-contract plan examples/onboarding_conversion/contract.yaml --json
```

The onboarding example claims an 8% improvement from a redesign. The declared before/after design leaves the minimum contract at BLOCK. The planner turns the validator's findings into four requests.

| Finding | Request |
| --- | --- |
| CC301 · BLOCK | Have a qualified reviewer assess the causal wording against the study design. |
| CC203 · REVIEW | Retrieve the uncertainty method and interval or standard error. |
| CC204 · REVIEW | Compare segment counts and shares before and after launch. |
| CC304 · REVIEW | Document alternative explanations and unresolved confounders. |

The planner prints one request per finding, with blockers first. A READY contract returns an empty list.
Use `-` to read YAML or JSON from stdin. Successful inspection exits 0, even for BLOCK or REVIEW. Input errors exit 2. Use `validate` for verdict-based CI gates.

For agent handoffs, the [plan schema](schemas/evidence-plan-v1.schema.json) embeds the complete validation report.
Each request points to `validation.findings[finding_index]` using a zero-based index in the original order.
Use `route` to separate evidence collection from human review. Return source references and leave unavailable evidence unresolved.
The command never fetches evidence, edits claims or approves a finding. Rerun validation after independent review of any revised contract.

## What it does

The initial `minimum-v0.1` profile checks a small set of explicit claim/evidence mismatches:

- required claim scope, metric, population, time window, sample size, and provenance;
- relative comparisons without a baseline;
- missing comparison groups;
- causal language paired with non-causal designs;
- randomized claims without validated assignment;
- quasi-experimental claims without documented identifying assumptions;
- observational before/after comparisons without a composition-stability check;
- inferential claims without uncertainty information;
- comparison claims without a declared multiplicity assessment;
- declared multiple comparisons without an adjustment strategy or rationale;
- qualitative magnitude claims without a numeric estimate and scale;
- undeclared missingness or unlocked metric definitions;
- mandatory qualified human review for every causal claim in `minimum-v0.1`.

It produces:

- `READY`: no implemented `REVIEW` or `BLOCK` rule fired;
- `REVIEW`: the declared minimum contract still needs judgment or missing checks;
- `BLOCK`: the submitted claim exceeds or violates the declared evidence contract.

These verdicts describe **contract status**, not scientific validity.

The selected profile can also be inspected without scraping Markdown or Python source:

```bash
claim-contract profile show minimum-v0.1 --json
```

The profile manifest exposes each rule's ID, severity, consumed fields, short trigger, and known boundary. It is inspection metadata, not another validator. See [docs/PROFILE_MANIFEST.md](docs/PROFILE_MANIFEST.md).

Saved profile manifests can be compared mechanically across revisions:

```bash
claim-contract profile diff before-profile.json after-profile.json
claim-contract profile diff before-profile.json after-profile.json --json
```

The diff is aligned to the same `profile-manifest-semantics-v1` identity used by report bindings. It reports profile metadata drift, rule additions/removals, rule-field changes, and rule-order drift, but deliberately does **not** classify changes as breaking, compatible, safe, or scientifically improved. See [docs/PROFILE_DIFF.md](docs/PROFILE_DIFF.md).

A validated contract can also be exported as bounded context for downstream chart work:

```bash
claim-contract handoff chart examples/descriptive_summary/contract.yaml > chart-handoff.json
```

The handoff carries exact claim/scope/provenance/caveat context, the validation verdict and findings, and the bound contract identity. It deliberately contains **no chart recommendation, mark, encoding, aggregation, scale, or visual interpretation**. See [docs/CHART_HANDOFF.md](docs/CHART_HANDOFF.md).

The open claim ledger can be inspected without directly parsing YAML:

```bash
claim-contract ledger list --status OPEN --json
claim-contract ledger show CCL-002 --json
```

These commands expose recorded ledger state only. They do **not** evaluate free-text `support_if` / `refute_if`, infer a status, or mutate the ledger. See [docs/LEDGER_INSPECTION.md](docs/LEDGER_INSPECTION.md).

## Optional claim map UI

The repository includes an optional read-only React frontend for exploring the claim graph and
claim provenance without turning the UI into another validator.

```bash
claim-contract ui export
cd ui
npm install
npm run dev
```

The graph view links each claim to its recorded ledger metadata: claim text, status, scope,
`provenance.recorded_at`, record reference, creation snapshot, and repository evidence refs.
An optional [`claims/provenance.yaml`](claims/provenance.yaml) sidecar can add explicit source
files and database lineage such as Athena database/table plus the query ref, query digest, or
deliberately included query text.

The exporter is read-only. It does not execute SQL, discover lineage, inspect database contents,
adjudicate a claim, or change READY / REVIEW / BLOCK. Raw query text becomes part of the static
browser bundle, so sensitive SQL should be represented by ref/hash instead.

See [docs/CLAIM_UI.md](docs/CLAIM_UI.md) for the provenance contract and privacy boundary.

## Verdict gallery

| Example | Expected verdict | What it demonstrates |
| --- | --- | --- |
| [`descriptive_summary`](examples/descriptive_summary/contract.yaml) | `READY` | A complete descriptive declaration satisfies the implemented minimum rules. |
| [`missing_uncertainty`](examples/missing_uncertainty/) | `REVIEW` | A comparison estimate still needs uncertainty information or an explicit scope decision. |
| [`onboarding_conversion`](examples/onboarding_conversion/) | `BLOCK` | Observational before/after evidence does not support causal language. |

The exact verdicts and rule IDs are locked by tests. See the full [example gallery](examples/README.md).

## Adversarial fixtures

The [`examples/adversarial`](examples/adversarial/) gallery exercises the harness where formal output is easiest to overtrust:

- a mechanically `READY` contract whose declarations were not independently verified;
- a quasi-experimental causal claim with undocumented identifying assumptions;
- an agent that converts `READY` into false scientific approval.

These fixtures are intentionally not product demos. They make the boundaries executable and lock the safe interpretation in tests.

## Install and try it

Requires Python 3.10+.

Install the CLI directly from GitHub:

```bash
python -m pip install "git+https://github.com/tmusser/claim-contract.git"
claim-contract --version
```

If you prefer an isolated CLI environment, `pipx` works too:

```bash
pipx install "git+https://github.com/tmusser/claim-contract.git"
```

### GitHub Action

The repository also ships a thin composite action that delegates directly to the same CLI
verdict and exit-code semantics:

```yaml
- name: Check analytical claim contract
  uses: tmusser/claim-contract@main
  with:
    contract: path/to/contract.yaml
    warnings-as-errors: "true"
```

`warnings-as-errors` defaults to `false`: `REVIEW` passes by default, while `BLOCK`
fails. Set it to `true` when CI should fail on either `REVIEW` or `BLOCK`. The action
sets up Python 3.12, installs the exact action revision, and runs `claim-contract validate`;
it does not implement a second verdict classifier or reinterpret the report.

`@main` is convenient for trying the action, but it is a moving ref. Pin a release tag or
full commit SHA for a reproducible production gate.

To run the bundled examples, clone the repository and install the package without development dependencies:

```bash
git clone https://github.com/tmusser/claim-contract.git
cd claim-contract
python -m pip install .
claim-contract validate examples/onboarding_conversion/contract.yaml
```

Contributor setup and tests are documented in [Development](#development).

Representative output:

```text
Verdict: BLOCK
Profile: minimum-v0.1
Scientific validation: false
Scope: The submitted fields were checked against implemented minimum-contract rules. This is not scientific validation.

BLOCK CC301 claim.text
  Causal language is not eligible under design 'observational_before_after'.
  Action: Use non-causal wording or provide an eligible design and its required diagnostics.

REVIEW CC204 evidence.checks.composition_stability_assessed
  Composition stability was not assessed for an observational before/after comparison.

Not evaluated:
- whether the data are accurate, representative, or free of leakage
- whether the analysis code is correct or reproducible
- whether the model or statistical method is appropriate
- whether causal identifying assumptions are actually true
- whether the claim is useful, material, ethical, or decision-worthy
```

## Contract format

A contract is one YAML or JSON document containing a proposed claim and declared evidence:

```yaml
version: "0.1"
profile: minimum-v0.1

claim:
  text: "The onboarding redesign improved seven-day activation by 8%."
  type: causal
  population: new users
  time_window: "2026-04-01/2026-06-30"
  metric:
    name: seven_day_activation_rate
    unit: proportion
    definition: "Users activated within seven days / eligible new users"
  comparison:
    baseline: pre_launch
    comparison: post_launch

evidence:
  design: observational_before_after
  sample_size: 18420
  estimate:
    value: 0.08
    scale: relative
    baseline_value: 0.25
  uncertainty: null
  provenance:
    source: warehouse.funnel_events
  checks:
    metric_definition_locked: true
    missingness_assessed: true
    composition_stability_assessed: false
    treatment_assignment_validated: false
    identifying_assumptions_documented: false
    multiple_comparisons_assessed: true
  caveats: []
```

The complete runnable example is in [`examples/onboarding_conversion/`](examples/onboarding_conversion/). See [docs/RULES.md](docs/RULES.md) for the human rule reference and declared multiplicity fields.

The canonical structural shape for this profile is published as [`schemas/contract-minimum-v0.1.schema.json`](schemas/contract-minimum-v0.1.schema.json). Schema validity is separate from the `READY` / `REVIEW` / `BLOCK` rule engine: `claim-contract validate` does not turn schema failures into parser errors. See [docs/CONTRACT_SCHEMA.md](docs/CONTRACT_SCHEMA.md) for the boundary and tooling guidance.

## CLI

```bash
claim-contract --version
claim-contract demo
claim-contract demo --case block --format markdown
claim-contract demo --export ./my-demo-contracts
claim-contract demo --json
claim-contract validate path/to/contract.yaml
claim-contract validate path/to/contract.yaml --json
claim-contract validate path/to/contract.yaml --format json
claim-contract validate path/to/contract.yaml --warnings-as-errors
claim-contract trace path/to/contract.yaml
claim-contract trace path/to/contract.yaml --json
claim-contract receipts inspect path/to/contract.yaml path/to/receipts.yaml
claim-contract receipts inspect path/to/contract.yaml path/to/receipts.yaml --json
claim-contract assumptions list examples/assumptions_ledger/ledger.yaml --contract examples/assumptions_ledger/contract.yaml --json
claim-contract assumptions show examples/assumptions_ledger/ledger.yaml continuity_at_cutoff --contract examples/assumptions_ledger/contract.yaml
claim-contract assumptions verify examples/assumptions_ledger/ledger.yaml --contract examples/assumptions_ledger/contract.yaml --json
claim-contract assumptions audit examples/assumptions_ledger/ledger.yaml --contract examples/assumptions_ledger/contract.yaml --json
claim-contract contract diff baseline.yaml returned.yaml --fail-on-change --json
claim-contract packet check path/to/packet.md
claim-contract packet check path/to/packet.md --json
claim-contract packet verify path/to/packet.md --json
claim-contract packet manifest create path/to/packet-dir --json
claim-contract packet manifest verify path/to/packet-dir --json
claim-contract packet audit path/to/packet-dir --task retained/task.yaml --baseline retained/contracts --json
claim-contract handoff chart path/to/contract.yaml
claim-contract handoff chart path/to/contract.yaml --warnings-as-errors
claim-contract profile show minimum-v0.1
claim-contract profile show minimum-v0.1 --json
claim-contract profile diff before-profile.json after-profile.json
claim-contract profile diff before-profile.json after-profile.json --json
claim-contract ledger list --status OPEN
claim-contract ledger list --status OPEN --json
claim-contract ledger show CCL-002
claim-contract ledger show CCL-002 --json
claim-contract ledger verify claims/ledger.yaml
claim-contract graph prune --json
claim-contract ui export
claim-contract dag inspect examples/claim_dag/dag.yaml
claim-contract dag render examples/claim_dag/dag.yaml
```

`trace` is read-only rule-path inspection: a successfully produced trace exits `0` even when its embedded verdict is `REVIEW` or `BLOCK`; malformed input exits `2`. Use `validate` when exit status should gate on the verdict. See [Rule trace inspection](docs/RULE_TRACE.md).

`receipts inspect` reports retained repository refs for applicable declared evidence fields. Unreceipted fields are informational and do not change the validation verdict. Contract-binding drift or broken pinned refs make receipt integrity invalid and exit `1`; malformed receipt input exits `2`. A resolved receipt does not verify the declaration it points at. See [Evidence receipts](docs/EVIDENCE_RECEIPTS.md).

`packet check` checks local inline links and images relative to the Markdown packet and parses linked JSON files. Run it after copying or moving a packet. It exits `0` when the targets resolve and linked JSON parses, `1` for a missing or absolute target or unparseable JSON, and `2` for a packet input error. Link integrity only. This does not validate any claim, contract, or evidence.

`packet verify` checks a strictly formatted `## Validation summary` table against returned `contracts/` and `validate/` artifacts, comparing verbatim claim text, saved verdicts and every rule/severity/path finding. It reruns the installed deterministic validator to detect report drift and reports unlisted/duplicated artifacts. It exits `0` on matching summaries, `1` for consistency failures, and `2` when the packet cannot be read. This does not authenticate reports or validate the underlying science. See [packet verification](docs/PACKET_VERIFY.md).

`packet manifest create` snapshots a dedicated completed packet directory using SHA-256 hashes, relative paths, and contract/report bindings. `packet manifest verify` checks the copied directory for missing, modified, or extra files without rerunning current rules; retain the original manifest digest separately for a pinned comparison. See [portable packet manifests](docs/PACKET_MANIFEST.md).

For Claude-to-Codex packet authoring, use the [persistent output delegation recipe](docs/PACKET_DELEGATION.md). The caller chooses a writable packet directory inside its project before launch, and the child writes the Markdown, declared contracts, and validator outputs directly there while using a read-only tool checkout.

`contract diff --fail-on-change` exits `1` for any detected parsed field change, even when both verdicts are BLOCK, and emits the full diff. Unchanged declarations exit `0`; input errors exit `2`. The [review baseline workflow](docs/REVIEW_BASELINE.md) retains supplied declarations, requires reasons and sources for proposals, and assigns acceptance to the caller. It also covers deterministic preflight, focused reviews, and separate reporting of declaration gaps and observed analytical issues.

`packet audit` reconciles a caller-retained structured task and baseline inventory with per-check and per-question `review-work.json` records in the returned packet, flagging omitted, blocked, or unsupported work. It checks record coverage and artifact presence, not execution or analytical quality. See [review work audit](docs/REVIEW_AUDIT.md).

`assumptions list/show/verify` inspect the optional v1 assumptions sidecar and compare exact parsed-contract identity, profile-manifest semantics, version, profile, and claim wording. List/show preserve inspection even when identity drifts; verify exits nonzero on a mismatch. Recorded lifecycle states are **not truth states**, and no validator verdict changes. See [assumptions inspection](docs/ASSUMPTIONS_INSPECTION.md). The opt-in [lifecycle audit](docs/ASSUMPTIONS_LIFECYCLE_AUDIT.md) also flags local supersession cycles, contradictory event chronology, and alias ambiguity. Warnings need not fail CI unless requested.

The [caller task controls](docs/REVIEW_TASK.md) and [ready-to-edit task template](templates/review-task.yaml) let a calling agent select contracts, source scope, inspection focus, prioritized questions, proposal mode, effort targets, and report detail. The receiver records its effective assignment and returns answers with completed or blocked work. Effort targets are prompt guidance; hard limits belong in the caller's runtime.

The canonical command surface is `claim-contract ...`. The older
`claim-contract-graph prune ...` and `claim-dag inspect|render ...` executables remain
available as backwards-compatible aliases and use the same parser/runner implementation.

`--json` is a shortcut for `--format json` on commands that support formatted output. `handoff chart` is JSON-only because its output is a versioned downstream artifact. `ledger list` / `show` default to `claims/ledger.yaml` and accept an alternate ledger path positionally. `--version` prints the installed package version without requiring a contract file.

Exit behavior for validation and chart handoff uses the same verdict gate:

- `READY` exits `0`.
- `REVIEW` exits `0` by default and `1` with `--warnings-as-errors`.
- `BLOCK` exits `1`.
- malformed or unexportable input exits `2`.

A `REVIEW` or `BLOCK` chart handoff is still emitted when validation completed, so downstream tooling cannot mistake transport for approval.

`profile show` exits `0` for a supported profile and `2` for an unsupported profile. `profile diff` exits `0` for a completed comparison and `2` for malformed or unsupported manifest input. Neither command executes analytical validation or produces a compatibility judgment.

`ledger list` / `show` exit `0` for successful inspection and `2` for ledger-input errors. They never use exit `1` because they do not adjudicate claims. `ledger verify` remains a separate read-only provenance check.

`ui export` exits `0` after writing a read-only static bundle and `2` for malformed ledger, graph, provenance, or output inputs. It does not execute validation or adjudication.

The `demo` command is an illustrative, non-gating gallery. Its JSON output contains the source declarations and actual validator reports; the versioned [demo schema](schemas/claim-demo-v1.schema.json) preserves the same scientific-validation boundaries. A bundled BLOCK does not make `demo` fail. See [docs/DEMO.md](docs/DEMO.md).

## Machine-readable contract

JSON validation reports use `claim_contract.report`; rule-path inspection uses `claim_contract.rule_trace`; receipt inspection uses `claim_contract.evidence_receipt_inspection`; JSON input failures use `claim_contract.error`; profile inspection uses `claim_contract.profile_manifest`; profile drift inspection uses `claim_contract.profile_diff`; chart handoff uses `claim_contract.chart_handoff`; ledger list/show uses `claim_contract.ledger_inspection`; the optional React map consumes `claim_contract.claim_ui_bundle`. Each currently has its own schema family at `schema_version: "1.0"`.

Machine-readable validation/trace/receipt/profile/handoff documents preserve the interpretation boundary with `scientific_validation: false`, an explicit scope notice, and a non-empty `not_evaluated` list where defined by their schemas. Profile diff additionally carries `automatic_compatibility_classification: false`; ledger inspection preserves the source ledger scope notice and explicitly carries `automatic_adjudication: false` and `mutates_ledger: false`.

Published schemas:

- [`schemas/contract-minimum-v0.1.schema.json`](schemas/contract-minimum-v0.1.schema.json) — canonical input shape for the `minimum-v0.1` profile
- [`schemas/profile-manifest-v1.schema.json`](schemas/profile-manifest-v1.schema.json) — machine-readable profile/rule metadata
- [`schemas/profile-diff-v1.schema.json`](schemas/profile-diff-v1.schema.json) — mechanical drift between saved profile manifests
- [`schemas/chart-handoff-v1.schema.json`](schemas/chart-handoff-v1.schema.json) — strict bounded context for downstream chart work
- [`schemas/ledger-inspection-v1.schema.json`](schemas/ledger-inspection-v1.schema.json) — read-only machine-readable ledger inspection
- [`schemas/claim-provenance-v1.schema.json`](schemas/claim-provenance-v1.schema.json) — optional declared file/database/query lineage for claim-map inspection
- [`schemas/claim-ui-bundle-v1.schema.json`](schemas/claim-ui-bundle-v1.schema.json) — static read-only data bundle consumed by the React claim map
- [`schemas/report-v1.schema.json`](schemas/report-v1.schema.json)
- [`schemas/rule-trace-v1.schema.json`](schemas/rule-trace-v1.schema.json) — deterministic per-rule applicability/outcome trace
- [`schemas/evidence-receipts-v1.schema.json`](schemas/evidence-receipts-v1.schema.json) — optional contract-bound receipt sidecar input
- [`schemas/evidence-receipt-inspection-v1.schema.json`](schemas/evidence-receipt-inspection-v1.schema.json) — receipt coverage and pinned-ref integrity inspection
- [`schemas/error-v1.schema.json`](schemas/error-v1.schema.json)

See [docs/MACHINE_READABLE.md](docs/MACHINE_READABLE.md) for output compatibility guarantees, [docs/CLAIM_UI.md](docs/CLAIM_UI.md) for the optional React claim-map boundary, [docs/EVIDENCE_RECEIPTS.md](docs/EVIDENCE_RECEIPTS.md) for the receipt boundary, [docs/PROFILE_DIFF.md](docs/PROFILE_DIFF.md) for profile-drift boundaries, [docs/CHART_HANDOFF.md](docs/CHART_HANDOFF.md) for the cross-tool boundary, [docs/LEDGER_INSPECTION.md](docs/LEDGER_INSPECTION.md) for the ledger inspection boundary, and [docs/PROFILE_MANIFEST.md](docs/PROFILE_MANIFEST.md) for profile-manifest semantics. See [docs/CONTRACT_SCHEMA.md](docs/CONTRACT_SCHEMA.md) for input-schema scope and compatibility.

## Python API

```python
from claim_contract import (
    build_chart_handoff,
    get_profile_manifest,
    load_contract,
    validate_contract,
)

contract = load_contract("examples/onboarding_conversion/contract.yaml")
report = validate_contract(contract)
manifest = get_profile_manifest("minimum-v0.1")
handoff = build_chart_handoff(contract)

print(report.verdict)
print(manifest.rule("CC301").known_boundary)
print(handoff.to_dict()["destination"])
for finding in report.findings:
    print(finding.severity, finding.rule_id, finding.message)
```

## Why no automatic rewrite?

The first release does not rewrite a blocked claim into a supposedly safe one. Rewriting can silently create a different analytical assertion and make the harness look more intelligent than it is.

Instead, findings identify the violated boundary and the required action. The analyst or agent must revise the claim or supply better evidence, then run the contract again.

## Agent usage

Agents must read [AGENTS.md](AGENTS.md). In particular, they must not translate `READY` into words such as “true,” “valid,” “proven,” “scientifically sound,” or “causal.”

A safe agent summary is:

> The declared minimum contract is READY under `minimum-v0.1`. This result does not validate the underlying science or analysis.

### Optional `claim-foil` skill

The repository also ships [`skills/claim-foil/SKILL.md`](skills/claim-foil/SKILL.md), an upstream adversarial reasoning step for proposed analytical claims.

`claim-foil` generates the 1-3 strongest materially distinct rival explanations it can justify exploring from the supplied context, keeps `OBSERVED` evidence separate from generated `FOIL` hypotheses, and requires a concrete `DISCRIMINATOR` for every retained foil. It deliberately does **not** produce a contract verdict or treat a foil as refutation.

See the [worked onboarding example](skills/claim-foil/EXAMPLE.md).

### Optional `claim-implicit` skill

[`skills/claim-implicit/SKILL.md`](skills/claim-implicit/SKILL.md) inventories the **unstated, decision-relevant propositions** an operator may need to examine before accepting an analytical interpretation or an explicitly proposed action.

It separates the source claim and declarations from packet-local `IMPLICIT_CANDIDATE` statements; each candidate has a concrete input trigger, a consequence if false, an unknown, an inspectable check, and a suggested operator choice. The skill deliberately rejects generic caveats, unrequested business decisions, and unsupported extrapolations. It is an **agent reasoning guide**, not a CLI command, automatic parser, claim ledger entry, or a new verdict.

The [24-case claim-implicit utility benchmark](benchmarks/claim-implicit/README.md) freezes a strong baseline comparison, human-review rubric, and scoring harness for precision, recall, unsupported candidates, duplication, actionability, and abstention. Reference proposals are **not yet independently adjudicated**; there are no empirical model results in the freeze.

See the [source-anchored onboarding inventory](skills/claim-implicit/EXAMPLE.md). Unlike `claim-foil` (competing explanations), `claim-implicit` makes hidden **warrants and conditional decision bridges** visible for the operator to accept, investigate, or discard.

## Relationship to chart-contract

`claim-implicit` surfaces **unstated warrants and decision assumptions for operator review**.

`claim-foil` stress-tests **alternative interpretations before validation**.

`claim-contract` checks **evidence-to-language integrity**.

The bounded chart handoff preserves the exact claim, analytical scope, caveats, validation status, and contract identity that downstream chart work is allowed to inherit.

`chart-contract` then checks **claim-to-visual integrity** on the concrete chart/spec and its data/claim inputs.

```text
analysis
  → optional claim-implicit inventory (human triage)
  → optional claim-foil
  → claim-contract
  → bounded chart handoff
  → chart authoring
  → chart-contract audit
  → human analytical judgment
```

The handoff is not a chart generator or adapter. `chart-contract` still performs its own independent audit, and neither tool replaces analytical judgment.

## Roadmap

See [ROADMAP.md](ROADMAP.md) for possible directions and explicit non-goals. The roadmap is intentionally non-promissory: new rules must earn their place with a concrete failure mode, inspectable inputs, tests, and documented blind spots.

## Development

```bash
python -m pip install -e ".[dev]"
pytest -q
python -m claim_contract.cli validate examples/descriptive_summary/contract.yaml
```

## License

MIT. See [LICENSE](LICENSE).
