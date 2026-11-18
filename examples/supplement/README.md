# Supplemental portfolio exports

These worked examples compare small sets of pinned CallSigner portfolios. Each example supplies an ordered query list, an independently pinned registry and graph per column, a fixed evaluation time, and an exact image. All dataset labels, UUIDs, and seeds are public synthetic fixtures.

| Example | Columns | Queries | Representative result |
| --- | --- | --- | --- |
| Field closure | Full and Field paired | HARBOR, INSPECT, CHECKLIST, FIELD, PUBLISH | INSPECT reaches the requested task, checklist and field team. PUBLISH is absent from the paired Field registry. |
| Review packaging | Full, Review graph-only and Review paired | INSPECT, PUBLISH, FIELD | INSPECT is typed in Full, registry-only in Review graph-only, and absent in Review paired. |
| Joint handoff | Field paired, Review paired and Yard Full | Harbor INSPECT, Harbor PUBLISH, Harbor CHECKLIST, Yard INSPECT | CHECKLIST is typed in both Harbor selections. The two INSPECT envelopes stay in their own scopes. |

Start with the [Harbor project fixture](../project/README.md) for the original small graph and its 21 envelopes. The [portfolio replay](../portfolios/README.md) constructs the Field and Review projections. This supplement also creates a three-record Yard registry with its own scope. Yard contains an INSPECT task and a CREW entity under the YARD project. The task has one assignment link to CREW. The fixture code defines the public seed and fixed UUIDs. Each input file records the expected canonical registry and graph SHA-256 digests.

## Generate and check

Install CallSigner, then run these commands from the checkout root.

~~~sh
python examples/supplement/replay.py --check
mkdir -p build
python examples/supplement/replay.py --emit build/supplement
~~~

The check regenerates every case and compares the structured exports and PNGs byte for byte. It verifies the row and column order, 31 expected outcomes, and the image dimensions and full digest in each output. The emit command requires a new directory. Its `inputs/` folder holds the pinned snapshots. The three `*.input.json` files hold the complete exporter specifications. Each case has a subdirectory containing `portfolio.json` and `portfolio.png`. The [published receipt](receipt.json) pins each specification and both outputs.

To review or send one exact pair, use the CLI directly with its generated specification.

~~~sh
callsigner portfolio export build/supplement/packaging.input.json --output-dir build/review-repeat
cmp build/supplement/packaging/portfolio.json build/review-repeat/portfolio.json
cmp build/supplement/packaging/portfolio.png build/review-repeat/portfolio.png
~~~

For the other examples, select `closure.input.json` or `composition.input.json` and a fresh output directory. Relative snapshot paths resolve from the specification's directory. Keep the spec with the generated inputs to reproduce the handoff.

## Read the outputs

| Case | Structured JSON | PNG |
| --- | --- | --- |
| Field closure | [Closure](closure.json) | [Closure matrix](../../manuscript/figures/supplement-closure.png) |
| Review packaging | [Packaging](packaging.json) | [Packaging matrix](../../manuscript/figures/supplement-packaging.png) |
| Joint handoff | [Composition](composition.json) | [Joint matrix](../../manuscript/figures/supplement-composition.png) |

**Typed** means both lookups succeeded. **Registry only** means a binding was found without a typed graph record. **Absent** means the selected registry did not contain an in-scope value. **Out of scope** means the namespace or epoch differs. A row label only identifies the displayed probe. The envelope's bytes determine its scope and lookup key.

The PNG digest checks the rendered file. The structured JSON retains inputs that may produce the same visible result, including the original envelope strings and selected canonical snapshot digests. Digest selection and authority for distributing data remain application decisions.
