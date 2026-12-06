# Inspecting and verifying assumptions-ledger bindings

The optional assumptions ledger is an author/reviewer-owned sidecar, not part of
the deterministic `minimum-v0.1` validation rules. These **read-only** commands
make its recorded review states and exact contract/profile identities inspectable.

## Commands

```bash
# View the complete recorded inventory and its binding status.
claim-contract assumptions list examples/assumptions_ledger/ledger.yaml \
  --contract examples/assumptions_ledger/contract.yaml --json

# Filter recorded states without changing their meaning or the binding checks.
claim-contract assumptions list examples/assumptions_ledger/ledger.yaml \
  --contract examples/assumptions_ledger/contract.yaml --status CHALLENGED

# Read one exact stable assumption ID, including its stated evidence refs and challenge.
claim-contract assumptions show examples/assumptions_ledger/ledger.yaml \
  no_precise_cutoff_manipulation \
  --contract examples/assumptions_ledger/contract.yaml --json

# Exit 1 if the ledger is detached from the current contract/profile.
claim-contract assumptions verify examples/assumptions_ledger/ledger.yaml \
  --contract examples/assumptions_ledger/contract.yaml --json

# Compare with a *provided, saved* profile snapshot instead of the installed profile.
claim-contract assumptions verify examples/assumptions_ledger/ledger.yaml \
  --contract examples/assumptions_ledger/contract.yaml \
  --profile-manifest /path/to/frozen-profile.json --json
```

## Optional lineage and chronology audit

Run `claim-contract assumptions audit LEDGER --contract CONTRACT --json` to check relationships across cards, local predecessor cycles, date ordering, and ambiguous aliases. The audit reuses exact binding verification, reports ERROR/WARN/INFO findings, and can promote WARN to a failing exit with `--warnings-as-errors`. It does not require external predecessor IDs to be present in the same ledger. See [lifecycle audit](ASSUMPTIONS_LIFECYCLE_AUDIT.md).

## What is checked

The reader checks the v1 ledger's required fields, unique stable IDs, allowed
categories and lifecycle states, and required event records and reference fields.
Malformed/ambiguous input, including duplicate YAML/JSON keys, is rejected.
The published
[assumptions-ledger schema](../schemas/assumptions-ledger-v1.schema.json)
remains the canonical structural contract.

Binding comparisons explicitly report `MATCH` or `MISMATCH` for:

| Check | Comparison |
| --- | --- |
| `contract_sha256` | Ledger `parsed-contract-v1` digest vs the current parsed contract |
| `profile_manifest_sha256` | Ledger `profile-manifest-semantics-v1` digest vs the selected profile manifest |
| `contract_version` | Ledger version vs current contract version |
| `contract_profile` | Ledger profile vs current contract profile |
| `manifest_profile` | Ledger profile vs the selected profile manifest name |
| `claim_text` | Ledger's verbatim claim text vs current `claim.text` |

With no `--profile-manifest`, the selected profile is the **currently installed**
manifest for the contract's profile. A newer installed profile may therefore
cause expected historical drift. Supply a frozen manifest explicitly when
checking the ledger against the **historical** semantic ruleset.
The output marks `profile_source` as `installed` or `supplied`. A match
against historical semantics does **not** imply compatibility with current rules.

The output includes the saved and current identity values, a list of mismatched
fields, total and status counts, optional status/ID filters, and exact cards.
Statuses are `OPEN`, `REVIEWED`, `CHALLENGED`, `RETIRED`.
An empty filter result is normal; total counts still describe the whole ledger.
`show` rejects unknown IDs instead of silently returning an empty card.

## Exit codes and machine-readable output

- `list` and `show`: `0` if inspection succeeds, **even if** their JSON/text
  output reports `binding.status: MISMATCH`. Inspection is not a gate.
- `verify`: `0` if all binding fields match, `1` if any differ; it returns
  counts/identity checks but no card contents.
- Every command: `2` for a missing/unreadable/malformed input, an unknown
  assumption ID, an unsupported profile, or invalid binding syntax.

`--json` emits
`claim_contract.assumptions_inspection` v1, documented in
[schemas/assumptions-inspection-v1.schema.json](../schemas/assumptions-inspection-v1.schema.json).
All outputs explicitly state `scientific_validation: false`,
`automatic_adjudication: false`, `mutates_contract: false`, and
`changes_validation_verdict: false`. Input errors use a structured
`error.message` envelope while preserving the same interpretation boundary.

## Limits

A binding match proves only identity under the documented canonicalizations.
It is **not** cryptographic authentication of the producer, independent
verification of diagnostic evidence, or proof that an assumption is true.
`REVIEWED` means only that a review record was supplied; `CHALLENGED` means
that a challenge was recorded, not that the underlying assumption is disproven.

The commands do **not** open evidence refs, execute statistical checks,
automatically infer missing assumptions, advance lifecycle states, modify
contracts or ledgers, update a DAG, or reinterpret `READY`, `REVIEW`, or
`BLOCK`. They do not compare analytical methods or classify profile
compatibility. Use the normal validator separately and require human review for
the interpretation of recorded assumptions.
