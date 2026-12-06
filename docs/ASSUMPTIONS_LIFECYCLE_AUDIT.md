# Assumptions lifecycle and supersession audit

PR #41 introduced `assumptions list/show/verify` for recorded assumption
statuses and exact contract/profile identity. That v1 reader checks each card
individually, but cannot detect contradictions **between cards** or the
chronology of review, challenge and retirement. This optional command adds
deterministic record-hygiene checks without changing the v1 ledger or rule set.

## Run

```bash
claim-contract assumptions audit examples/assumptions_ledger/ledger.yaml \
  --contract examples/assumptions_ledger/contract.yaml --json

# Optionally fail CI for warnings as well as errors:
claim-contract assumptions audit examples/assumptions_ledger/ledger.yaml \
  --contract examples/assumptions_ledger/contract.yaml --warnings-as-errors

# Compare against saved profile semantics for historical records:
claim-contract assumptions audit examples/assumptions_ledger/ledger.yaml \
  --contract examples/assumptions_ledger/contract.yaml \
  --profile-manifest /path/to/frozen-profile.json --json
```

## Findings and implications

| Severity | Code | Interpretation |
| --- | --- | --- |
| ERROR | `SELF_SUPERSESSION` | The card points to itself as its predecessor |
| ERROR | `SUPERSESSION_CYCLE` | A cycle of predecessor relationships exists within this ledger |
| ERROR | `SUCCESSOR_PREDATES_PREDECESSOR` | The successor was recorded before its local predecessor |
| ERROR | `LIFECYCLE_TIME_ORDER` | A recorded review, challenge, or retirement predates an earlier lifecycle event |
| WARN | `PREDECESSOR_NOT_RETIRED` | A locally superseded card remains non-retired |
| WARN | `BRANCHED_SUPERSESSION` | Multiple local cards identify the same predecessor |
| WARN | `AMBIGUOUS_ALIAS` | An alias conflicts with another card's alias or stable ID |
| WARN | `SELF_ALIAS` | An alias repeats the card's own stable ID |
| INFO | `EXTERNAL_PREDECESSOR` | A predecessor is absent locally and might be in retained history |

WARN findings are prompts for human review. Branching revisions can be
intentional, and a successor may be recorded before a predecessor is formally
retired. External predecessor IDs are not considered broken automatically:
one ledger need not contain the entire history. Only references **within**
the supplied ledger are checked for cycles and local ordering.

The recorded timestamps are compared as timezone-aware instants, not
lexicographically. They are self-reported metadata, not authenticated
execution traces. This audit neither assesses whether the underlying
analytical premise is needed nor judges diagnostic evidence.

## Exit behavior

- `0` — exact contract/profile binding matches; no ERROR; WARN allowed unless
  `--warnings-as-errors` is supplied.
- `1` — any ERROR, binding drift, or WARN under `--warnings-as-errors`.
- `2` — malformed/unreadable ledger, contract, or profile manifest.

INFO does not fail even with `--warnings-as-errors`. The JSON envelope has
schema type `claim_contract.assumptions_lifecycle_audit`, includes the
original binding checks, `passed`, severity counts, and source-addressable
findings (`assumption_id`, `field`, `related_id`). See the
[output schema](../schemas/assumptions-lifecycle-audit-v1.schema.json).

This is a read-only record-integrity gate. It does not fetch evidence refs,
verify historical files, establish assumption truth, certify a reviewer,
modify lifecycle state, or change READY / REVIEW / BLOCK. The original
`assumptions verify` remains an unchanged identity-only gate.
