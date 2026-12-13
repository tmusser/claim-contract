# Examples

The examples form a small executable verdict gallery for `minimum-v0.1`.

For a **one-command version that also works from an installed wheel without cloning the repo**, run `claim-contract demo`. It validates bundled copies of these three YAML contracts with the same rules, prints readable findings and next actions, and optionally exports safe-to-edit copies. See [demo walkthrough](../docs/DEMO.md).

| Example | Expected verdict | Expected findings | What it demonstrates |
| --- | --- | --- | --- |
| [`descriptive_summary`](descriptive_summary/contract.yaml) | `READY` | none | A complete descriptive declaration satisfies the implemented minimum rules. |
| [`missing_uncertainty`](missing_uncertainty/) | `REVIEW` | `CC203` | A comparison estimate still needs uncertainty information or an explicit scope decision. |
| [`onboarding_conversion`](onboarding_conversion/) | `BLOCK` | `CC203`, `CC204`, `CC301`, `CC304` | Observational before/after evidence does not support causal language. |

Run all three:

```bash
claim-contract validate examples/descriptive_summary/contract.yaml
claim-contract validate examples/missing_uncertainty/contract.yaml
claim-contract validate examples/onboarding_conversion/contract.yaml
```

These expected verdicts are locked by `tests/test_examples.py`. They describe declared-contract status, not scientific validity.

## Bound assumptions ledger

The [`assumptions_ledger`](assumptions_ledger/) fixture is a separate sidecar-artifact example rather than a fourth verdict-gallery case. It binds typed assumption cards to an exact contract and profile-manifest identity and demonstrates `REVIEWED` versus `CHALLENGED` lifecycle state without changing `minimum-v0.1` verdict semantics.

See [`docs/ASSUMPTIONS_LEDGER.md`](../docs/ASSUMPTIONS_LEDGER.md) for the artifact boundary.

## Optional claim DAG

The [`claim_dag`](claim_dag/) fixture demonstrates a separate dependency sidecar for analyses whose argument structure has become difficult to inspect linearly. It shows two root claims sharing an intermediate claim, a watched assumption, and an explicitly missing evidence dependency.

Use `claim-contract dag inspect examples/claim_dag/dag.yaml` for structural exposure/blast-radius triage or `claim-contract dag render examples/claim_dag/dag.yaml` for Mermaid source. The DAG does not produce or reinterpret `READY`, `REVIEW`, or `BLOCK` and deliberately has no numeric fragility score.

See [`docs/CLAIM_DAG.md`](../docs/CLAIM_DAG.md) for the graph and propagation boundaries.

## Adversarial fixtures

The [`adversarial`](adversarial/) gallery covers three different failure surfaces:

- mechanically `READY` output built from unverified declarations;
- causal language with undeclared quasi-experimental assumptions;
- downstream agent prose that converts `READY` into false scientific approval.

These fixtures are locked by `tests/test_adversarial_examples.py`. A `READY` adversarial fixture is intentionally not evidence that the underlying analysis is sound.
