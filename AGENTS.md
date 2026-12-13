# Agent instructions

This repository is designed to be callable by AI agents, but agents must preserve its limitations.

## Required interpretation

Always describe a verdict as the status of the **declared minimum contract**.

Use:

> The declared minimum contract is READY under `minimum-v0.1`. This does not validate the underlying science or analysis.

Never translate `READY` into:

- true
- correct
- valid analysis
- proven
- statistically sound
- scientifically sound
- unbiased
- causal
- safe to publish

## Demo gallery boundary

`claim-contract demo` runs the validator on **synthetic declarations** shipped inside the wheel. Never treat its sample estimates, checks, provenance, or READY status as verified measurements. The demo is illustrative and always returns success when it successfully renders, even for an intentional BLOCK. Use `claim-contract validate` on separately supplied contracts for actual gates. Exported example YAML must be replaced with supported source declarations before use. See [docs/DEMO.md](docs/DEMO.md).

## Do not invent evidence

- Do not set a check to `true` unless the input or an executed verification step supports it.
- Do not infer sample size, provenance, uncertainty, baseline values, diagnostics, design, the number of comparisons considered, or a multiplicity adjustment from plausible context.
- Do not treat a numeric estimate as proof that qualitative magnitude language is substantively justified.
- Missing evidence must remain missing.
- Do not downgrade a claim type merely to obtain `READY` without showing the user the changed wording and analytical meaning.

## Review baseline boundary

Before delegating a review, retain the supplied contracts and source text in a
caller-controlled, read-only baseline outside the child's writable output.
Preserve exact claim text, type, population, metric definitions, checks, and
unknowns. Keep the full and selected contract inventories and actual source and
validator revisions.

- Compare returned contracts against that baseline with
  `claim-contract contract diff baseline.yaml returned.yaml --fail-on-change --json`.
  Check the selected inventory too. Exit one requires inspection even when verdicts match.
- Place proposed edits in separate files with a field-level diff, reason, source
  locator or UNKNOWN, and an explicit user acceptance decision before adoption.
  A reviewer cannot approve its own proposal or infer a declaration from context.
- Explain the analytical meaning and disappearing findings when proposing a type
  change. Never overwrite the original baseline to make an edit disappear.
- Run deterministic validation first and surface shared declaration gaps.
  Let the caller select scope, focus, and effort targets through `TASK_FILE`.
  Two or three claims are a suggested pilot; an explicit assignment takes
  precedence. Record effective controls and completed, blocked, or not-requested
  checks in the review log. See [caller controls](docs/REVIEW_TASK.md).
- By default, retain wording checks, denominator and definition inspections, and
  uncovered-sentence inventories. Honor explicit inspection focus while preserving
  baseline diffs, raw validator reports, report bindings, and link checks.
  Attribute findings to the checks that produced them. Group missing declarations separately from declared failures and observed
  analytical issues, while retaining the full validator reports.
- Preserve every unknown until supplied evidence or an executed check supports
  changing it. Equal BLOCK verdicts do not imply equal analytical quality.

See [the review baseline workflow](docs/REVIEW_BASELINE.md) for proposal records,
version retention, and caller completion checks.

## Evidence receipt boundary

Evidence receipts make support references inspectable; they do not verify evidence.

Use:

```bash
claim-contract receipts inspect contract.yaml receipts.yaml --json
```

when an agent needs to check whether applicable declared `evidence.*` fields have retained,
commit-pinned repository refs.

- Never translate `RECEIPTED` into “verified,” “proven,” “validated,” or “supported.”
- A resolving ref establishes path existence at the pinned revision only.
- Do not infer that the referenced artifact contains the claimed calculation or that the calculation is correct.
- Do not flip a contract check to `true` merely because a receipt exists.
- `UNRECEIPTED` is a coverage gap, not a new `REVIEW` or `BLOCK` finding.
- Receipt inspection never changes READY / REVIEW / BLOCK.
- Preserve `scientific_validation: false`, `automatic_verification: false`, and `changes_validation_verdict: false` when forwarding the inspection envelope.
- If the receipt sidecar's contract binding mismatches, do not attribute any recorded receipt coverage to the new contract.

See [docs/EVIDENCE_RECEIPTS.md](docs/EVIDENCE_RECEIPTS.md).

## Do not hide REVIEW

A `REVIEW` verdict means human judgment is still required. Do not summarize it as a pass.

## Do not treat BLOCK as automatic falsity

`BLOCK` means the submitted claim violates the selected minimum contract. It does not prove the claim is false. The contract may be incomplete or conservative.

## Input schema boundary

The published [`minimum-v0.1` input schema](schemas/contract-minimum-v0.1.schema.json) checks canonical document structure and primitive field types. It is not a substitute for `claim-contract validate`.

- Do not translate schema conformance into `READY`.
- Do not treat a schema-valid causal or comparative contract as evidence that the claim is supported.
- Do not skip the deterministic rule engine after a schema check when a contract verdict is needed.
- Preserve missing rule-level evidence as missing; do not fill fields merely to satisfy a schema or obtain a cleaner verdict.

See [docs/CONTRACT_SCHEMA.md](docs/CONTRACT_SCHEMA.md) for the structural-versus-rule boundary.

## Profile manifest boundary

Use this command when an agent needs to inspect the active rule contract without scraping Markdown or source code:

```bash
claim-contract profile show minimum-v0.1 --json
```

The profile manifest is descriptive metadata, not a verdict and not a second validator.

- `consumed_fields` means the rule reads those declared fields; it does not mean those fields are sufficient to establish analytical correctness.
- `trigger` is a concise description of executable rule logic, not a machine-executable replacement for that logic.
- `known_boundary` describes what the rule does not establish; do not omit or reverse that limitation when summarizing the rule.
- Do not fill missing contract fields merely because the manifest says a rule consumes them.
- Do not translate a rule list, rule severity, manifest-schema match, or profile-manifest digest into scientific approval.

New contract-bound reports may carry `contract.profile_manifest_binding`. That digest identifies the semantic machine-readable manifest associated with the report; it does not prove that the saved findings were authentically executed by that ruleset. The top-level manifest `tool` block is intentionally excluded from the digest, so package-version-only changes do not imply ruleset drift.

See [docs/PROFILE_MANIFEST.md](docs/PROFILE_MANIFEST.md).

## Chart handoff boundary

Use the bounded chart handoff only to preserve declared claim context across the `claim-contract` → `chart-contract` boundary:

```bash
claim-contract handoff chart contract.yaml > chart-handoff.json
```

The handoff is not a chart recommendation and not an approval artifact.

- Preserve the exact `claim.text`; do not soften or rewrite it merely because chart authoring would be easier.
- Preserve population, time window, metric/unit, provenance source, caveats, validation verdict, and every finding.
- Preserve the contract input binding; do not detach the handoff from the contract that produced it.
- Do not inject report-only `profile_manifest_binding` metadata into chart-handoff v1; its strict schema does not currently define that field.
- Do not add chart type, mark, encoding, aggregation, scale, normalization, or visual-style recommendations to the v1 handoff.
- A `REVIEW` or `BLOCK` handoff remains unresolved downstream; transport does not upgrade it.
- `claim-contract READY` does not imply that any particular visualization is safe or accurate.
- `chart-contract` must still audit the concrete chart/spec independently.

The handoff schema is intentionally closed-world. See [docs/CHART_HANDOFF.md](docs/CHART_HANDOFF.md).

## Preserve the machine-readable envelope

When returning machine-readable results to another agent, preserve:

- `schema_version` and `type`;
- `tool` and `contract` metadata, including `contract.version`, `contract.input_binding`, and `contract.profile_manifest_binding` when present;
- `verdict`, `profile`, and `claim_text` for reports;
- `scientific_validation` (which is always `false`);
- `scope_notice`;
- `not_evaluated`;
- `summary` and every non-PASS finding;
- the structured `error` object for error envelopes;
- profile metadata, `rule_count`, and complete `rules` entries when forwarding a profile manifest;
- destination, claim, evidence context, validation, and contract metadata when forwarding a chart handoff;
- source-ledger metadata, inspection metadata, and complete recorded claim objects when forwarding a ledger inspection.

Do not strip these fields to save tokens. Do not construct a replacement “compact” object that omits the interpretation boundary.

Before reusing a saved bound report beside a contract, run:

```bash
claim-contract report verify report.json --contract contract.yaml
```

A current matching report verifies both the parsed contract identity and any present profile-manifest identity. Historical report-v1 artifacts without `profile_manifest_binding` remain contract-verifiable and are reported as profile `UNBOUND`. Neither result authenticates the report, proves that the analysis is correct, proves the findings were genuinely executed by the bound ruleset, or upgrades the verdict.

Consumers should accept additive fields within the same schema major version where the relevant schema permits them. The chart-handoff v1 schema is intentionally strict and does not permit undeclared additions. See [docs/MACHINE_READABLE.md](docs/MACHINE_READABLE.md).

The [`agent_misuse`](examples/adversarial/agent_misuse/) fixture contrasts an unsafe summary with a compliant one. The unsafe version is not an alternate style; it is an example of semantic corruption during handoff.

## No automatic claim laundering

Do not rewrite a blocked causal or magnitude claim into a softer sentence and present it as approved without rerunning the contract on the revised claim.

## Claim-foil boundary

The optional [`claim-foil`](skills/claim-foil/SKILL.md) skill is an upstream adversarial reasoning step, not another validator.

When using it:

- keep `OBSERVED`, `FOIL`, `UNKNOWN`, and `DISCRIMINATOR` visibly distinct;
- treat every foil as a hypothesis until supplied evidence bears on it;
- do not convert an unresolved foil into a claim that the original assertion is false;
- do not mark a contract field complete merely because the skill named a useful discriminator;
- do not let `claim-foil` emit or reinterpret `READY`, `REVIEW`, or `BLOCK`;
- run the deterministic contract normally after the foil pass if a contract verdict is needed.

See [`skills/claim-foil/EXAMPLE.md`](skills/claim-foil/EXAMPLE.md) for a worked example against the existing onboarding conversion fixture.

## Claim-implicit boundary

The optional [`claim-implicit`](skills/claim-implicit/SKILL.md) skill is an operator-facing inventory of **candidate** unstated propositions, not an assertion that those propositions are true or automatically entailed.

When using it:

- quote the supplied explicit claim and any explicitly proposed decision without strengthening their meaning;
- retain `IMPLICIT_CANDIDATE`, `DECLARED`, `OBSERVED`, and `UNKNOWN` as distinct categories, with locators for source-triggered statements;
- include only candidates whose failure could materially change the supplied interpretation or decision, and give each a concrete check;
- do not invent operator recommendations, future scope extensions, completed checks, causal proof, or statistical significance;
- treat `IC-##` IDs as packet-local, not ledger `CCL-###` IDs;
- never write a candidate into a ledger, DAG, graph, assumptions ledger, or contract without explicit adoption and that artifact's normal process;
- do not treat zero retained candidates as evidence that an analysis passed review or as a `READY` verdict.

See [the onboarding example](skills/claim-implicit/EXAMPLE.md). The [operator-utility benchmark](benchmarks/claim-implicit/README.md) is a *pre-run evaluation freeze*: its example reference targets are author proposals, not independent labels. Preserve their separation from independently adjudicated gold, agent outputs, and manually reviewed matches; do not claim a performance advantage without observed evidence. This does not change `minimum-v0.1` behavior.

## Assumptions-ledger inspection boundary

Use `claim-contract assumptions list/show` to inspect recorded states, and `assumptions verify` to gate on mismatch with the exact supplied contract and profile semantics. These operations are read-only and do not infer assumption truth, promote status, modify a contract, or change READY/REVIEW/BLOCK. A saved `--profile-manifest` can verify historical bindings but does not assert compatibility with installed rules. Preserve the ledger's claimed REVIEWED/CHALLENGED states and do not treat referenced evidence as independently inspected. See [docs/ASSUMPTIONS_INSPECTION.md](docs/ASSUMPTIONS_INSPECTION.md). Use the optional [lifecycle audit](docs/ASSUMPTIONS_LIFECYCLE_AUDIT.md) to flag only deterministic record contradictions and review-worthy relationships. Unknown predecessors may exist in prior ledgers; do not claim absent local history is necessarily a broken dependency.

## Packet link boundary

Keep each review packet beside, or link it to, the contracts and validator outputs it cites.
Run `claim-contract packet check path/to/packet.md` after every copy or move.
A pass means only that the links resolve, with a syntax check for linked JSON files.

For delegated reviews, include the strict `## Validation summary` table
described in [docs/PACKET_VERIFY.md](docs/PACKET_VERIFY.md), then run
`claim-contract packet verify path/to/packet.md`. Preserve exact claim text,
the captured validator verdict, and every `rule_id/severity/path` finding.
A consistency pass does not verify scientific evidence, prove validator
authenticity, or replace the caller-retained baseline diff and report binding
checks. Never hide a finding by leaving it out of the table.

For a structured task, record each selected contract's three focus slots and each question in `review-work.json` as specified by [review work audit](docs/REVIEW_AUDIT.md). The caller runs `packet audit` against its independent task and baseline. A clean audit does not prove an inspection occurred; blocked and missing work must remain visible.

For a portable handoff, finalize the packet before creating its manifest. The caller retains the manifest digest separately, then verifies the copied directory. See [portable packet manifests](docs/PACKET_MANIFEST.md). Do not rewrite a manifest to conceal changed or missing artifacts; do not claim hashes establish scientific validity or review completeness.

When delegating packet authoring, the calling agent must choose a persistent
output directory in its project and make that directory writable in the child's
environment before launch. The child writes the packet, declared contracts, and
unaltered validator stdout directly there. Keep the tool checkout and review
inputs read-only. Check links at the final destination before reporting completion.
If the child cannot access that destination, report the blocked path or missing
mount before authoring.

See [the caller launch recipe](docs/PACKET_DELEGATION.md) for Claude-to-Codex
delegation, required paths, validator output capture, and completion checks.

Link integrity only. This does not validate any claim, contract, or evidence.

## Claim map UI boundary

The optional React claim map is a read-only inspection surface over declared ledger, graph, and provenance metadata.

Use:

```bash
claim-contract ui export
```

to generate the static browser bundle.

- Do not treat graph position, connectivity, or visual prominence as evidence that a claim is true, supported, important, or prioritized.
- Do not infer database lineage from SQL, filenames, table names, or repository history. Add it only when explicitly declared in `claims/provenance.yaml`.
- Do not execute query refs or raw SQL merely to populate the UI.
- Do not put credentials, secrets, sensitive literals, or data rows into `query.text`; the generated bundle is browser-readable static JSON.
- Prefer a query ref plus optional SHA-256 when exact SQL should remain outside the browser bundle.
- Preserve `read_only: true`, `scientific_validation: false`, and `automatic_adjudication: false` when forwarding a UI bundle.
- Route browser-loaded bundle data through `ui/src/bundle.js`; do not replace runtime parsing with a TypeScript cast or trust a custom `VITE_CLAIM_BUNDLE_URL` by default.
- When the UI bundle v1 contract changes, update the browser parser and its Node-native malformed-bundle tests in the same change so frontend assumptions cannot silently drift from the export contract.
- A `#claim=CCL-###` URL fragment selects a claim only within the loaded, validated UI bundle. It is not a revision-pinned evidence ref, a report binding, or an adjudication result; stale/unknown claim links fall back visibly.
- The UI must not mutate `claims/ledger.yaml`, `claims/graph.yaml`, or `claims/provenance.yaml`.

See [docs/CLAIM_UI.md](docs/CLAIM_UI.md).

## Open claim ledger

The repository-level [`claims/ledger.yaml`](claims/ledger.yaml) is a separate evidence backlog for product and research claims that have not been earned yet.

Agents may inspect recorded ledger state without directly parsing YAML:

```bash
claim-contract ledger list --status OPEN --json
claim-contract ledger show CCL-002 --json
```

These are inspection commands, not adjudication commands.

- Treat `status` as recorded state only; do not claim the inspection command independently verified it.
- Do not evaluate free-text `support_if` or `refute_if` conditions merely because they are exposed in JSON.
- Preserve `automatic_adjudication: false`, `mutates_ledger: false`, and the inspection notice when forwarding the envelope.
- `ledger list --status ...` filters the recorded `status` field only; it does not derive a status from evidence.
- `ledger show` returns the recorded claim entry; it does not decide whether the claim should change state.
- Use `ledger verify` separately when commit-pinned provenance references need to be checked. Provenance verification still does not adjudicate the judge contract.

See [docs/LEDGER_INSPECTION.md](docs/LEDGER_INSPECTION.md) for the inspection contract.

When adding or adjudicating a ledger entry:

- use only the recorded scope, frozen `support_if` / `refute_if` conditions, and referenced evidence;
- preserve the claim's creation provenance separately from later evidence and judgment;
- do not invent a historical `generated_at`; use `null` when the true generation time was not retained;
- resolve repository-relative `context_snapshot.refs` at the pinned `repository_revision`, not at today's `main`;
- do not rewrite creation provenance to match later evidence or repository state;
- do not infer missing benchmark results, labels, sample sizes, model settings, or other evidence;
- use `SUPPORT_MET` / `REFUTE_MET` only for the recorded scoped condition, never as synonyms for “proven,” “true,” or “false”;
- use `INCONCLUSIVE` when evaluated evidence meets neither frozen condition cleanly;
- leave the claim `OPEN` when required evidence has not actually been evaluated;
- record exact evidence references and judge provenance when changing status;
- create a new claim ID if the claim or judge rule changes materially after evidence has been observed rather than moving the goalposts in place.

See [docs/CLAIM_LEDGER.md](docs/CLAIM_LEDGER.md) for the full workflow.
