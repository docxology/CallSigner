# CallSigner

CallSigner gives you compact codes to carry references between notes, task trackers, documents, and team handoffs. Paste a code for a task into a note, for instance, and a reader with the selected data can recover the task's identity, title, linked documents, and recorded assignee. The same workflow works for a project, a document, or a team.

## From a shared code to a usable record

1. **Share a code.** Derive a code for an enrolled identity and copy its envelope into the place you work. The canonical envelope carries the namespace and epoch.
2. **Decode it.** `callsigner decode` checks the envelope checksum and reads the scope and code value. A pinned lookup can take the same envelope directly.
3. **Look up the record.** Supply the registry and its expected SHA-256 digest to `callsigner expand` to recover the canonical UUID and callsign. Also supply the graph and its expected digest to `callsigner project resolve` to get the record's kind, title, and outgoing links. Use the UUIDs to join results to application records and follow links such as task to document or document to author.
4. **Compare what different views resolve.** `callsigner portfolio export` applies the same set of codes to several selected registry and graph pairs. It writes structured JSON for inspection or processing and a deterministic PNG for review. For a reproducible comparison, supply the expected pins and a fixed evaluation time.
5. **Verify a received export.** `callsigner portfolio verify` checks both files against their expected SHA-256 digests and confirms the JSON binds the PNG. Obtain the expected digests through a trusted channel.

Your application supplies the registry and graph snapshots, chooses which digests to trust, and controls who receives the records or exports. The CallSigner commands work offline on the supplied data. You can keep a code in a task tracker or a document using its existing text fields.

## Worked examples

The fictional Harbor Access Survey shows a project with two tasks, two documents, and two teams. The Field team inspects a landing using the Field checklist. The Review desk publishes the Access guide, which quotes and links to the checklist's procedure. The project uses callsign `HARBOR`, and all seven records use the `harbor` namespace at epoch `7`.

The Field view starts from the inspection task, and the Review view starts from publication. Both retain the checklist and the Field team because publication also uses the checklist. The supplements compare these views, show what a registry binding can reveal when the graph omits its record, and use a separate Equipment Yard project to demonstrate a scope mismatch.

[Project walkthrough and citation](examples/project/README.md) · [Portfolio views](examples/portfolios/README.md) · [Worked exports](examples/supplement/README.md) · [Standalone Workshop, Archive, and Seed Library portfolios](examples/case_portfolios/README.md) · [Graphical abstract](manuscript/figures/graphical-abstract.png) · [Manuscript heading callsigns and lookup replay](examples/heading-index/README.md)

[Documentation index](docs/README.md)

## Install and try

Requires Python 3.12 or later. From a source checkout or unpacked source distribution, create a virtual environment and install the package. Use the Python 3.12 or later interpreter available on your system.

~~~sh
python -m venv .venv
. .venv/bin/activate
python -m pip install .
callsigner --version
callsigner decode cs1:harbor:7:b:trbp43qh6amskji5s6nqb6zwph:a55hh2
callsigner registry validate examples/registry-v1.json
~~~

The decode command above parses the HARBOR project envelope. The Harbor walkthrough looks up a document, checks its citation, and resolves all seven project records and their declared links. The portfolio replay distinguishes a typed result, a registry binding without a graph record, and a registry miss. The worked exports produce a separate JSON and PNG pair for each small case. Their published fixture pins and fixed UTC times make the results reproducible. Follow the [publication portfolio audit](docs/portfolio-export.md#export-and-audit-a-publication-portfolio) to compare a complete project roster, trace task dependencies and document credits, and verify both output files.

## Interfaces and contracts

| Layer | Entry point | Contract |
| --- | --- | --- |
| Codec | `derive`, `decode`, `verify` | Exact derivation inputs, canonical envelopes, surfaces, and checksums. [Protocol](docs/protocol.md) |
| Registry | `schema`, `registry`, `expand` | Canonical bytes, local membership, freshness, and update policy. [Registry snapshots](docs/registry-format.md) |
| Project graph | `project schema`, `project canonicalize`, `project validate`, `project resolve` | Typed records and relationships under registry and graph pins. [Project graphs](docs/project-graph.md) |
| Portfolio export | `portfolio export`, `portfolio verify` | Ordered lookup results, a deterministic PNG, and exact-byte verification. [Export contract](docs/portfolio-export.md) |
| Reference | Console command and Python package | [Command reference](docs/cli.md) · [Python API](docs/python-api.md) |
| Lookup | `Registry.expand_decoded` behind every resolver | One exact lookup, its rejection order, and where an optional index may take part. [Lookup invariants](docs/lookup-invariants.md) |
| Development | Tests, independent oracles, packaging, and rendering | [Validation and packaging](docs/testing.md) · [Manuscript build](docs/manuscript-build.md) |
| Research | `experiments/lookup/`, outside the installed package | [Decision record](docs/research/decision-record.md) · [Measurements](docs/research/lookup-evidence.md) · [Follow-up measurements](docs/research/lookup-extensions.md) · [Claim ledger](docs/research/claim-ledger.md) · [Trust and disclosure](docs/research/trust-and-disclosure.md) · [Conditional tracks](docs/research/conditional-tracks.md) |

The codec derives a 128-bit value from a UUIDv7 and a secret seed in a named namespace and epoch. It uses Python's standard library and renders the value as proquints, z-base-32, or a fixed experimental emoji alphabet. Registry and graph validation use bundled JSON Schemas through `jsonschema`. A check compiled from the same schemas confirms clearly valid input first, and the full validator decides everything else, including every rejection. Export uses the same offline lookup pipeline. A checksum supports transcription checks. Keyed derivation checks a static match with the supplied seed. Registry and graph lookups establish membership in selected local data. Static envelopes are replayable. The application chooses the pins, controls access, and authenticates counterparties. [Design and assurance](docs/design-decisions.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

## Lookup stays a dictionary

The registry resolves a value with a hash map. Sorted tables, learned rank models, and membership filters were built and measured against it in `experiments/lookup/`. None improved a real workload: the lookup is already the smallest cost between an envelope and a result, and decoding and snapshot validation dominate. The [decision record](docs/research/decision-record.md) gives the measurements and the reasoning.
