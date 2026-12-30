# CallSigner

For a development build, cite the version from `callsigner --version` and its Git commit.
For the published paper, use the [1.0.1 edition DOI](https://doi.org/10.5281/zenodo.24955337).
[Citation metadata](CITATION.cff) · [Version history](docs/guides/versioning-and-releases.md)

Put a CallSigner code in a note or report so someone else can look up the task or document record in their local files. In the fictional Harbor survey, the code finds the task *Inspect the landing* and its links to the Field checklist and assigned team. A boat landing is where people board and leave boats. A separate check traces a quotation in the Access guide to the exact checklist revision. [Try the Harbor example](examples/project/README.md)

CallSigner is a Python package and command-line tool. A code carries a scoped value and a transcription checksum. The registry maps the value to a UUID and callsign. Its matching project graph adds the record type, title, and links. You can try the same code with different sets of files before sharing them. [Compare lookup results](docs/portfolio-export.md)

## Install and try

From a checkout or unpacked source distribution, create a virtual environment with Python 3.12 or later and install the package.

~~~sh
python -m venv .venv
. .venv/bin/activate
python -m pip install .
callsigner --version
callsigner decode cs1:cogsec:7:b:yye1rc4rkiu8xnr3ik7h3zxq9h:5ex33v
callsigner expand cs1:cogsec:7:b:yye1rc4rkiu8xnr3ik7h3zxq9h:5ex33v \
  --registry examples/registry-v1.json \
  --sha256 17a72bd4400b043ce50521915422c63af908acb3a25a43c6165999dd36930e92 \
  --at 2026-11-17T12:00:00Z
~~~

Decode reports the namespace, epoch, surface, and raw value. Expansion uses the published fixture pin and fixed time to resolve that value to `COGSEC-1` and its canonical UUID. The fixture contains assigned example values. [Registry fixture](examples/registry-v1.json)

In Python, use `callsigner.decode` to read the envelope and `Registry.from_json` to load the snapshot with an expected digest. Call `Registry.check_freshness` for time policy and `Registry.expand` for the lookup. [Python API](docs/python-api.md)

## From a shared code to a usable record

1. **Share a code.** Use `callsigner derive` with a UUIDv7, secret seed, namespace, and epoch to issue an envelope. Copy the complete envelope into an existing text field or pass it between programs.
2. **Decode it.** `callsigner decode` checks the envelope checksum and reads the scope and code value. A pinned lookup can take the same envelope directly.
3. **Resolve a binding or a typed record.** Supply the registry and its expected SHA-256 digest to `callsigner expand` to recover the canonical UUID and callsign. `callsigner project resolve` takes an additional graph and expected digest and returns a matching record's kind, title, and outgoing relations. Use the UUID to join the result to application data.
4. **Compare what different views resolve.** `callsigner portfolio export` applies the same set of codes to several selected registry and graph pairs. Set the expected pins and evaluation time in the export specification. The command writes structured JSON for inspection or processing and a deterministic PNG for review.
5. **Verify a received export.** `callsigner portfolio verify` checks both files against their expected SHA-256 digests and confirms the JSON binds the PNG. Obtain the expected digests through a trusted channel.

The checksum provides a public transcription check. A seed holder can use `callsigner verify` to check a static keyed derivation. Registry and graph lookups establish membership in the supplied snapshots. The application selects trusted pins, controls access, and authenticates counterparties. [Design and assurance](docs/design-decisions.md)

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

The standard-library codec renders each scoped 128-bit value as proquints, z-base-32, or a fixed experimental emoji alphabet. The registry and graph use bundled JSON Schemas with `jsonschema`. A check compiled from those schemas confirms clearly valid input first. The full validator decides all other cases. [Documentation index](docs/README.md) · [Security policy](SECURITY.md) · [Graphical abstract](manuscript/figures/graphical-abstract.png) · [Third-party notices](THIRD_PARTY_NOTICES.md)

## Worked examples

- Harbor Access Survey resolves a roster of tasks, documents, and teams and checks a citation against exact document revisions. The selected views and worked exports test typed hits, registry-only hits, misses, and scope mismatch. [Harbor walkthrough](examples/project/README.md) · [Portfolio views](examples/portfolios/README.md) · [Worked exports](examples/supplement/README.md) · [Publication portfolio audit](docs/portfolio-export.md#export-and-audit-a-publication-portfolio)
- Workshop Calibration, Community Archive Release, and Seed Library Exchange supply standalone replays for shared evidence, disclosure across views, and exact lookup across implementations. [Standalone portfolios](examples/case_portfolios/README.md)
- The manuscript registers its own headings as document records. Resolve an exact heading envelope and replay it across three selected views. [Heading index and replay](examples/heading-index/README.md)

## Lookup stays a dictionary

The registry resolves a value with a hash map. The experiments compare sorted
tables, learned rank models, and membership filters with that exact lookup.
The measured workloads did not justify replacing the dictionary. The decision
record describes each workload, where decoding and admission cost more than
lookup, and when the result should be revisited. [Lookup decision and evidence](docs/research/decision-record.md)

## Manuscript and citation

The CallSigner paper describes the protocol, its assurance boundaries, the Harbor
case, and the evidence behind the reference implementation. The 1.0.1 edition
is published on Zenodo as [10.5281/zenodo.24955337](https://doi.org/10.5281/zenodo.24955337),
with the rendered PDF also attached to the
[v1.0.1 release](https://github.com/docxology/CallSigner/releases/tag/v1.0.1). The concept DOI
[10.5281/zenodo.24908939](https://doi.org/10.5281/zenodo.24908939) always resolves to the latest
edition. The paper and
software use separate citation entries. [Manuscript guide](docs/manuscript/README.md) ·
[Citation metadata](CITATION.cff) · [Publication checklist](docs/publication/README.md)

## License

First-party CallSigner code and documentation are available under the [MIT License](LICENSE). See [third-party notices](THIRD_PARTY_NOTICES.md) for dependency, asset, and rendering-input terms.
