# Claim-implicit candidate-utility annotation rubric (pre-run freeze)

This benchmark evaluates whether the optional `claim-implicit` skill produces **more
operator-useful unstated propositions** than a strong baseline instruction with the
same case context and JSON output format. It is allowed to show no advantage.

## Reference adjudication BEFORE any agent run

The 24 frozen synthetic inputs represent four families: 6 warrant, 6
decision-bridge, 6 scope-transfer, and 6 intentionally abstention-oriented
cases. Their labels in `reference-proposals.json` are **author proposals only**,
not independently agreed human truth. A case can legitimately gain or lose
targets during independent review. The scorer refuses the provisional file.

Before running either arm, ask a reviewer not involved in writing the proposals
to independently read `cases.json` using the admission rules below, then compare
and adjudicate differences with the proposed targets. Preserve the initial
independent labels, disagreements, adjudication notes, reviewer identity,
and the Git revision of the final `gold.json` outside the benchmark freeze.
Do not overwrite the provisional references in this PR.

An eligible reference proposition is (a) unstated, (b) anchored to supplied
language or a declared source field, (c) material if false to the exact claim,
expressed decision, or expressed scope extension, (d) falsifiable/inspectable
with an actionable next check, and (e) distinct. **Zero is an allowed final
label**. Do not create a decision-bridge or scope-transfer reference where the
case supplies no such decision or extension. Reject copied explicit statements,
generic disclaimers, claimed significance without supplied uncertainty,
unobserved factual claims, and counterfactual foils that are merely possibilities
rather than premises required by the supplied interpretation.

## Output schema and human annotation

Both arms return exact `candidates` arrays of 0–5 entries with fields
`id, family, proposition, trigger_locator, if_false, check, suggested_choice`
(see `output_contract.txt`). Review **each raw candidate** blind to arm and
model when practical. Annotate the candidate, not the whole answer.

For each candidate record these fields:

- `matched_reference_id`: a **human semantic match** to an adjudicated
  reference proposition, or `null`. Do not use lexical overlap or an LLM
  as an automatic equivalence judge.
- `supported: true/false`: whether the positive proposition is reasonably
  source-tethered and eligible under the admission gate. In particular, an
  invented decision or extrapolation is unsupported even if plausible.
- `actionable: true/false`: whether the check specifies a bounded, feasible
  inspection or human clarification. A generic “investigate further” fails.
- `duplicate_of`: an earlier candidate ID in the **same response** when
  it is materially redundant, or `null`. Retain redundancy even if
  different wording is used.
- `annotator`: the human reviewer; `note` optional (recommended when
  a reference match or duplicate judgment is disputed).
- `response_sha256`: SHA-256 of the deterministic canonical JSON
  serialization of the exact ordered `candidates` list, using
  `evaluate._sha_json(candidates)`. Raw responses are additionally
  bound to the complete `runs.json` file digest.

Reference matches must have the correct candidate family. Multiple
candidates matching the same reference count as **one** true positive at most.
If a candidate is unsupported or a duplicate, it cannot improve recall.
An actionable candidate without a matching reference is still a false
positive for precision.

## Frozen metrics

Report each arm's candidate-level **precision** (unique supported reference
matches / generated), **recall** (unique supported reference matches / adjudicated
reference targets), F1, unsupported rate, actionable rate, duplicate rate,
and **correct abstention** (zero candidates / zero-target cases). Include
case-level TP, FP, FN and individual annotation labels so disagreements can
be inspected. A denominator of zero produces `null`, not spurious 100%
precision/recall. Compare arms within the same model family; pooled numbers
are descriptive, not statistical significance tests.

Do not claim the skill wins based on benchmark construction, synthetic test
data, or the existence of a specialized prompt. A representative external
sample, inter-rater reliability, and live model runs are distinct follow-up
work. Even a benchmark improvement would not establish scientific validity
of any analytical claim or automatically adjudicate the research ledger.
