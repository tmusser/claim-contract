# Changelog

## [Unreleased]

### Changed

- Contract diffs use parsed report-binding identity for scalar and list values, preserving boolean-versus-number changes that Python equality previously hid.

- Added static-host-friendly claim deep links, copy-link inspection, browser history navigation, and visible stale-link fallback. These navigate within the validated UI bundle without changing claim meaning or evidence authority.
- Hardened the React claim map with dependency-free runtime bundle validation, graph/claim cross-reference checks, abortable/retryable loading, a render error boundary, Node-native malformed-bundle regression tests, CI validation of the actual Python-exported browser bundle, and application chrome that surfaces bundle/schema/read-only state plus explicit ledger/graph/provenance sources without adding UI authority.
- Claim-map navigation now supports zoom, fit, center-on-selection, immediate-neighbor highlighting, clickable relationship traversal, provenance-aware search/filtering, copy affordances for refs/tables/hashes/SQL, denser inspector grouping, and responsive single-column layouts without changing the exported bundle schema.

### Added

- Added `claim-contract plan` to turn validation findings into evidence requests and human review tasks with a complete report in JSON.

- Added `claim-contract reconcile` to compare repeated claims across files by explicit ID and flag differences even when both contracts are READY.

- Added `claim-contract stress` to inspect how individual evidence omissions change findings and verdicts without editing the input.

- Zero-configuration `claim-contract demo` that runs bundled synthetic READY/REVIEW/BLOCK contracts through the real validator, renders terminal/Markdown/JSON galleries, and optionally exports editable YAML without clobbering user files. Includes wheel-contained resources, result schema, and an isolated installed-wheel CI smoke test.
- Opt-in `claim-contract assumptions audit` for local supersession cycles, recorded lifecycle chronology, ambiguous aliases, and predecessor-transition warnings. Includes an optional warnings-as-errors gate and versioned JSON schema; never adjudicates assumptions or changes verdicts.
- Read-only `claim-contract assumptions list/show/verify` with stable-ID and status inspection, structural/lifecycle guards, explicit parsed-contract/profile-manifest/version/claim-text binding comparisons, historical manifest support, and no changes to validator verdicts.
- Published `claim_contract.assumptions_inspection` v1 JSON output schema, human-readable diagnostics, and adversarial binding-drift tests.
- Frozen 24-case `claim-implicit` operator-utility benchmark with strong prompting baseline, six abstention cases, author-proposed reference targets explicitly awaiting independent adjudication, human-label rubric, and deterministic case-level scoring for precision, recall, unsupported candidates, duplication and actionable checks. No empirical model results are included.
- `claim-contract packet audit` for caller-retained structured task/inventory reconciliation, per-contract focus and question records, missing/blocked/unrequested work diagnostics, and supporting-artifact presence without analytical adjudication.
- `claim-contract packet manifest create|verify` for portable, byte-bound review packet inventories and declared contract/report identities, with optional caller-pinned manifest digest and no validator rerun during destination verification.
- `claim-contract packet verify` checks a strict operator-facing validation summary against unchanged returned contracts and captured validator reports, including exact claim wording, verdict, complete findings, matching report paths, duplicate/omitted artifacts, and deterministic report drift; output retains non-scientific-validation boundaries.
- Caller task template and controls for targeted/full/delta reviews, source scope, priorities, inspection focus, proposal mode, effort targets, and output detail. Delegation retains the exact assignment and distinguishes completed, blocked, and not-requested work.

- Opt-in `contract diff --fail-on-change` gate for returned-contract drift, with full text/JSON diffs even when verdicts match.
- Review baseline and proposal workflow for retained declarations, explicit acceptance, deterministic preflight, targeted inspections, and source/tool revision records in delegated packets.

- Caller-side Claude-to-Codex packet delegation recipe with an explicit persistent output directory, read-only input paths, direct validator output capture, and final-destination link checks.

- `claim-contract packet check` for checking relative Markdown packet links and linked JSON syntax in text or JSON output.

- Optional `claim-implicit` operator skill and grounded onboarding example for enumerating unstated, source-anchored warrants and decision-bridging propositions with concrete checks; packet-local suggestions do not create ledger entries, DAG edges, or verdicts.
- Optional React/Vite claim-map frontend for browsing declared claim-graph relationships and inspecting ledger provenance in a read-only side panel.
- `claim-contract ui export` for fusing `claims/ledger.yaml`, `claims/graph.yaml`, and optional `claims/provenance.yaml` into a versioned static `claim_contract.claim_ui_bundle` without executing queries or mutating source artifacts.
- Optional `claim_contract.claim_provenance` sidecar for explicit source-file and database/table/query lineage that remains separate from ledger v1.2 adjudication semantics.
- Published claim-provenance and claim-UI-bundle schemas plus Python and frontend build coverage.
- Optional `claim_contract.evidence_receipts` sidecar for binding retained repository refs to declared `evidence.*` fields without changing validator semantics or claiming that refs prove the declarations.
- `claim-contract receipts inspect <contract> <receipts> [--json]` plus versioned `claim_contract.evidence_receipt_inspection` output, deriving applicable receipt targets from the deterministic rule trace and separating informational coverage from contract/ref integrity failures.
- Published `schemas/evidence-receipts-v1.schema.json` and `schemas/evidence-receipt-inspection-v1.schema.json` with explicit `scientific_validation: false`, `automatic_verification: false`, and `changes_validation_verdict: false` boundaries.
- `claim-contract trace <contract> [--json]` for deterministic per-rule inspection with `TRIGGERED`, `PASS`, and `NOT_APPLICABLE` states derived from the same validator execution path rather than a parallel rules engine.
- Versioned `claim_contract.rule_trace` output and `schemas/rule-trace-v1.schema.json`, carrying exact contract/profile-manifest bindings, profile rule metadata, and embedded validator findings while preserving `scientific_validation: false` and `automatic_interpretation: false`.
- Root `action.yml` composite GitHub Action for CI gating with a required contract path and optional `warnings-as-errors`, delegating directly to the existing CLI after setting up Python 3.12.
- Optional `claim_contract.claim_dag` sidecar schema for explicit claim/assumption/evidence dependency graphs with `REQUIRES` / `SUPPORTED_BY` / `QUALIFIED_BY` edges, review-triage attention states, cycle rejection, and no numeric fragility score.
- `claim-dag inspect` structural exposure/blast-radius triage plus `claim-dag render` Mermaid output, with a worked onboarding fixture and regression tests that keep graph exposure separate from scientific adjudication and `READY` / `REVIEW` / `BLOCK` semantics.
- Frozen `benchmarks/ccl-001-agent-envelope` paired evaluation for CCL-001 with 30 synthetic report cases, an identical cross-arm summary instruction, a predeclared human unsafe-overstatement/verdict-reporting rubric, and an explicit no-model-results-in-freeze boundary.
- Deterministic CCL-001 stimulus builder plus machine-readable stimuli/result schemas and a scorer that requires complete paired runs across at least two model families, binds annotations to exact raw outputs, computes pooled/per-family judge-relevant rates, and deliberately does not adjudicate the ledger claim.
- Adversarial `claim-foil` failure gallery covering invented rival evidence, duplicate foil inflation, vague discriminators, absence-of-evidence inversion, no-foil endorsement, contract-field laundering, assumptions-ledger laundering, claim-type escalation, and generic family dumps.
- Versioned `claim_contract.assumptions_ledger` sidecar schema with stable typed assumption IDs, bounded scope/invalidation triggers, explicit `OPEN` / `REVIEWED` / `CHALLENGED` / `RETIRED` lifecycle records, and exact parsed-contract/profile-manifest bindings.
- Synthetic assumptions-ledger fixture and regression tests that lock lifecycle structure and identity while proving the sidecar does not change existing `minimum-v0.1` verdict semantics.
- Claim-ledger schema `1.2` with status-coupled judgment provenance: `SUPPORT_MET`, `REFUTE_MET`, and `INCONCLUSIVE` now require a completed judgment plus a commit-pinned `judgment.evidence_snapshot`, while `OPEN` remains explicitly unjudged and `RETIRED` remains administrative.
- `claim-contract ledger verify` now includes any frozen judgment evidence snapshot in its provenance result and fails when the pinned judgment revision or evidence refs do not resolve, without adjudicating whether the evidence supports the recorded status.
- `claim-contract report verify <report> --contract <contract> --profile-manifest <saved.json>` for checking a bound historical report against an explicitly supplied frozen profile-manifest identity instead of only the currently installed profile, while refusing to retroactively bind profile-unbound legacy reports.
- `claim-contract profile diff <before.json> <after.json>` for mechanical profile-manifest drift inspection aligned to `profile-manifest-semantics-v1`, including profile metadata changes, rule additions/removals, per-rule field changes, rule-order drift, and before/after semantic SHA-256 identities.
- Versioned `claim_contract.profile_diff` output and `schemas/profile-diff-v1.schema.json` with explicit `automatic_compatibility_classification: false`; top-level tool metadata is reported separately and remains excluded from semantic profile identity.
- Frozen `benchmarks/minimum-v0.1` corpus for CCL-002 with 50 synthetic analytical claim/evidence cases, 25 independently labeled blocking violations, 25 nonblocking/review cases, and a written rubric that does not encode expected validator verdicts or rule IDs.
- Deterministic benchmark evaluator that materializes frozen cases, reports BLOCK recall and false-BLOCK rate with case-level evidence, and binds future results to exact corpus/label bytes plus the semantic profile-manifest identity without automatically adjudicating CCL-002.
- Published `schemas/benchmark-result-v1.schema.json` plus repository tests that validate benchmark size/balance, label independence, mutation materialization, result-schema validity, and evaluator mechanics on a separate tiny fixture while deliberately leaving the frozen 50 cases unscored in the freeze commit.
- `claim-contract contract diff <before> <after>` with text and `--json` output for mechanical parsed-contract field diffs plus `READY | REVIEW | BLOCK` verdict transitions.
- Versioned `claim_contract.contract_diff` output and `schemas/contract-diff-v1.schema.json`, preserving missing-vs-null state and explicit non-interpretation/scientific-validation boundaries.
- Deterministic `profile-manifest-semantics-v1` SHA-256 bindings from new contract-bound reports to the semantic machine-readable profile manifest used by the report.
- Saved-report verification of present profile-manifest bindings, with explicit `MATCH` / `MISMATCH` / legacy `UNBOUND` output and preserved contract-verification behavior for historical report-v1 artifacts.
- `claim-contract ledger list [ledger] --status <STATUS> --json` and `claim-contract ledger show <CLAIM_ID> [ledger] --json` for read-only machine-readable ledger inspection without automatic adjudication.
- Versioned `claim_contract.ledger_inspection` output with an explicit `automatic_adjudication: false` / `mutates_ledger: false` boundary and published `schemas/ledger-inspection-v1.schema.json`.
- `-` as a first-class stdin contract source for validation and other contract-taking CLI paths, preserving existing verdict, JSON/error-envelope, and exit-code semantics.
- `claim-contract handoff chart <contract>` for emitting a strict JSON-only `claim_contract.chart_handoff` artifact targeted at `chart-contract`.
- Published `schemas/chart-handoff-v1.schema.json` covering exact claim text, metric/unit, population, time window, provenance source, caveats, validation status/findings, and the bound contract identity while explicitly excluding chart-design recommendations.
- Python `ChartHandoff` / `build_chart_handoff(...)` support plus schema, drift, blocked-claim, missing-field, and CLI exit-policy tests.
- `claim-contract profile show minimum-v0.1` with `--json` / `--format json` output for machine-readable profile inspection.
- Versioned `claim_contract.profile_manifest` documents with rule IDs, severities, consumed fields, short triggers, known boundaries, and preserved interpretation limits.
- Published `schemas/profile-manifest-v1.schema.json` plus drift tests that lock manifest IDs/severities against the executable validator and human rule table.
- Published `schemas/contract-minimum-v0.1.schema.json` as the Draft 2020-12 structural contract for canonical `minimum-v0.1` inputs.
- Contract-schema tests that validate every shipped contract, reject malformed structural fields, and lock the boundary between schema validity and `READY` / `REVIEW` / `BLOCK` rule semantics.
- Deterministic SHA-256 bindings from validation reports to the exact parsed contract content that produced them.
- `Report.matches_contract(...)` and `claim-contract report verify` for checking in-memory and saved reports against the contract being shared.
- Preservation of submitted contract `version` metadata inside generated machine-readable reports.
- `claim-contract ledger verify` for read-only resolution of commit-pinned claim-ledger context references against local Git history.
- Claim-ledger schema `1.1` with required creation provenance: generation time when known, durable record time, origin references, and a commit-pinned context snapshot.
- Backfilled provenance for CCL-001 through CCL-003 using the commit that first recorded the ledger while leaving unknown conversational generation timestamps explicitly `null`.
- CI coverage that validates provenance structure, RFC 3339 timestamps, pinned repository revisions, and continued publication of the legacy `1.0` ledger schema.
- Optional `claim-foil` skill for bounded adversarial stress-testing before deterministic contract validation.
- Worked `claim-foil` example that separates observed evidence, rival explanations, unknowns, and discriminating evidence.
- Repository test coverage that locks the skill's non-verdict and missing-evidence safety boundaries.
- Isolated `REVIEW` example for missing uncertainty.
- Executable `READY` / `REVIEW` / `BLOCK` example gallery.
- Parametrized tests that lock example verdicts and exact rule IDs.
- CI coverage for all three verdict paths and `--warnings-as-errors` behavior.
- `CC205` multiplicity assessment and handling checks for comparison claims.
- `CC206` effect-estimate requirement for qualitative magnitude claims.
- `--json` CLI shortcut for agent and tool-calling workflows.
- Non-promissory `ROADMAP.md` with explicit feature promotion gates and non-goals.
- Tests for multiplicity assessment, adjustment/rationale handling, magnitude language, and the JSON alias.
- Adversarial fixtures for false confidence, undeclared identifying assumptions, and downstream agent misuse.
- Tests that lock adversarial verdicts, rule IDs, and safe/unsafe agent-summary boundaries.
- Versioned `claim_contract.report` and `claim_contract.error` JSON envelopes.
- Published report and error JSON Schemas.
- Deterministic finding-count summaries and structured JSON input errors.
- Schema tests covering every example report and mandatory scope fields.
- A package-build CI job that builds both distributions, checks metadata, installs the wheel in isolation, and smoke-tests the installed CLI.
- A standard `claim-contract --version` command backed by the same package metadata used in JSON reports.

### Changed

- Unified graph-pruning and claim-DAG commands under the canonical `claim-contract graph ...` / `claim-contract dag ...` command tree while retaining `claim-contract-graph` and `claim-dag` as backwards-compatible executables backed by the same parser/runner functions.
- Hardened `claim-foil` with a five-part foil admission gate, evidence-source conservation, explicit no-negative-evidence-inversion rules, concrete discriminator-quality requirements, stop conditions, and a no-mutation boundary for assumptions-ledger lifecycle state.
- The live claim ledger now uses schema `1.2`; the published `1.0` and `1.1` ledger schemas remain available for historical consumers.
- Rule severities now come from the same registry used to emit profile manifests, while executable trigger logic and verdict semantics remain unchanged.
- Documented input-schema validation as a separate structural tooling layer; normal `claim-contract validate` continues to emit the existing rule verdicts rather than converting schema mismatches into parser errors.
- Generated v1 report envelopes now carry additive contract and profile-manifest identity metadata while the published v1 schema keeps those fields optional for legacy report compatibility.
- Added a CI badge and compact verdict gallery to the README.
- Expanded limitations and agent guidance for the blind spots of multiplicity and magnitude checks.
- Updated CI to exercise the `--json` alias.
- Linked the adversarial gallery from the README, examples index, limitations, agent instructions, and roadmap.
- Strengthened agent handoff requirements for machine-readable output.
- Documented machine-readable compatibility and semantic-breaking-change rules.
- Hardened CI with read-only permissions, disabled checkout credentials, pip caching, concurrency cancellation, job timeouts, and a complete Python 3.10-3.13 matrix.
- Made pytest fail closed on unknown configuration, undeclared markers, and unexpected `xfail` passes.
- Extended wheel smoke testing to verify the installed CLI version matches package metadata.

## [0.1.0] - 2026-07-12

### Added

- `minimum-v0.1` declared claim/evidence contract.
- Deterministic `READY`, `REVIEW`, and `BLOCK` verdicts.
- Fixed scope notice and explicit `not_evaluated` categories in every report.
- CLI, Python API, examples, tests, CI, MIT license, and agent instructions.
