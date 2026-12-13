# Instant verdict gallery

Try the real deterministic claim-contract validator **immediately after installing
the wheel**, without cloning the repository, downloading example files, using an API
key or connecting a model.

```bash
claim-contract demo
```

The demo includes three **synthetic, illustrative** contracts from the
existing [example gallery](../examples/README.md):

| Case | Reported status | Implemented findings |
| --- | --- | --- |
| `ready` | `READY` | No REVIEW/BLOCK rules fired |
| `review` | `REVIEW` | `CC203` — missing uncertainty |
| `block` | `BLOCK` | `CC203`, `CC204`, `CC301`, `CC304` — causal interpretation exceeds observational declarations, plus unresolved checks |

The bundled examples are validated with the same `validate_contract` path as
normal files, and the runtime checks that actual rule IDs/verdicts still match
the examples' expected fixture behavior. Output is **not** a simulated hard-coded
verdict. All demos are fictional. READY is not scientific approval.

## Explore, share, and reuse structure

```bash
# Show just the causal overclaim and its next actions.
claim-contract demo --case block

# Copy a shareable Markdown summary into a PR or review comment.
claim-contract demo --format markdown > verdict-gallery.md

# Consume complete machine-readable reports and source declarations.
claim-contract demo --json > verdict-gallery.json

# Export fresh editable fictional YAML files and a safety README.
claim-contract demo --export ./my-demo-contracts

# Disable color for a log, or force it for demos piped to a renderer.
claim-contract demo --color never
claim-contract demo --color always
```

The default terminal output colors READY green, REVIEW yellow, and BLOCK red
**only when connected to an interactive terminal**. `NO_COLOR` disables
automatic coloring. JSON and Markdown never include ANSI escapes.

`--case all|ready|review|block` picks the included contracts.
`--json` is the alias for `--format json`. The JSON is the versioned
`claim_contract.demo` output described in
[claim-demo-v1.schema.json](../schemas/claim-demo-v1.schema.json).

`--export NEW_DIR` writes the selected YAML files and a README into a new
directory, refusing an existing path rather than overwriting user files.
No file is written by default. The examples are bundled **inside the wheel**,
so export does not depend on the current working directory or a Git checkout.
Do not transplant the fictional sample sizes, source identifiers, estimates,
or check declarations into real analyses; replace them with actual evidence.

## Exit status and scope

Demo returns `0` whenever it successfully produces the requested illustration,
**including the intentional BLOCK case**. An invalid argument is rejected by the
CLI parser; an unreadable fixture, drift from expected fixture verdicts, or an
unsafe/unwritable export destination exits `2`. JSON input errors use the
existing `claim_contract.error` envelope.

Use `claim-contract validate your-contract.yaml` for normal verdict-based CI
gating; `demo` is never a proxy for acceptance of a claim. The gallery merely
illustrates checks on the supplied fields. The tool does not independently
inspect the sources, calculations, code, or statistical assumptions and does
not certify decision worthiness, scientific validity, or publication safety.

The package ships no extra dependencies for this feature. Test coverage checks
source-to-bundle equality, case-level reports, no unintended writes, safe export
and refusal to overwrite, color/Markdown/JSON output, and schema conformance.
A dedicated CI wheel smoke test runs the demo from **outside the repository**
to make sure the installed distribution contains its resources.
