# Portable portfolio evidence manifests

The source examples include a schema and helper for building a manifest from a standalone receipt and verifying its listed files against a bundle directory. Use the package's portfolio verifier for the version 1 JSON and PNG pair. [Example schema](../../examples/_common/evidence-manifest-v1.schema.json) · [Example helper](../../examples/_common/manifest.py) · [Package handoff verification](../portfolio-export.md#verify-a-handoff)

## What a manifest is

A manifest is one canonical JSON document that lists the files of a bundle with their SHA-256 digests and states what was checked. It is a table of contents with pins. It carries no authority: a confidence label, a filename, or a PNG digest says nothing about who produced the bundle. A recipient trusts a manifest only as far as they trust the channel that delivered its digest. [Signed distribution](signed-distribution.md) is the separate proposal for publisher authority.

## Shape

```json
{
  "format": "callsigner-evidence-manifest-v1",
  "title": "SEED LIBRARY EXCHANGE",
  "scope": {"namespace": "seedbank", "epoch": 2},
  "at": "2026-11-24T12:00:00Z",
  "inputs": {"rows": 8, "columns": 3},
  "columns": [
    {"label": "FULL", "registry": "snapshots/1-registry.json", "registry_sha256": "…",
     "graph": "snapshots/1-graph.json", "graph_sha256": "…",
     "citation": {"status": "verified", "missing_typed": []}}
  ],
  "citation": {"citing": {"path": "documents/listing.md", "sha256": "…", "locator": "listing-basis"},
               "cited": {"path": "documents/protocol.md", "sha256": "…", "locator": "viability-threshold"},
               "quote": "…"},
  "sha256": {"portfolio.json": "…", "portfolio.png": "…", "documents/listing.md": "…"}
}
```

`manifest.from_receipt` restates a `callsigner-standalone-example-v1` receipt and its export in this form. Emit a reference bundle with `python examples/case_portfolios/replay.py CASE --emit DIR` from the source root. The replay writes its case receipt. The helper can build canonical manifest bytes from that receipt and the export, then verify the listed files. [Standalone replays](../../examples/case_portfolios/README.md)

## Rules

- **Paths** identify regular files inside the bundle and use `/` between components. The verifier rejects absolute paths, dot segments, symlinks, and trailing slashes.
- **Limits.** The manifest is at most 64 KiB. A bundle lists at most 64 files. Each registry and graph keeps its own package limit. Documents are at most 1 MiB each.
- **Canonical form.** Sorted keys, compact separators, UTF-8, no trailing newline in the digested form.
- **Inventory.** The manifest pins every file it makes a claim about and omits its own filename.
- **Pins.** A column's registry and graph digests are canonical digests, as the package defines them. A document digest is over raw bytes.
- **Trusted pins.** The manifest's own digest reaches the recipient through a channel they already trust: a signed release, a reviewed commit, or a value read aloud. Digests inside an unauthenticated manifest only show internal consistency.

## What transfers to another view

| Evidence | Transfers to a different selected view? | Why |
| --- | --- | --- |
| Document bytes match their digests | Yes | It is a fact about the files alone |
| The quotation appears under both locators | Yes | It is a fact about the two documents |
| A registry or graph matches its canonical digest | Yes, for that file | Each snapshot is identified by its own digest |
| A record resolves to a typed result | No | It depends on the selected registry and graph |
| The citation's roles and edges are present | No | A reduced view may omit a record or an edge |
| PNG and JSON digests of an export | No | They are functions of the selected columns, rows, and time |
| Freshness | No | It depends on the evaluation time and each registry's validity interval |

The generic manifest verifier checks the listed file hashes, each column's snapshot pins and scope, and registry freshness at the stated UTC instant. The reported citation statuses are claims carried by the manifest. The standalone replay also checks the locator, quotation, source link, typed roles and edges, and reproduces the portfolio JSON and PNG. A full view reports `verified` where a reduced view can report `unavailable`.

## Failure vectors

The manifest verifier and standalone replay exercise the following cases.

| Vector | Covered today |
| --- | --- |
| A changed document byte | `tests/test_case_portfolios.py` |
| A locator that names no heading, a quotation absent from the cited section, a link that points elsewhere | `tests/test_example_citations.py` |
| A registry or graph pin that does not match | `tests/test_lookup_core.py` |
| A graph bound to another registry | `tests/test_lookup_core.py` |
| A missing typed record, reported as `unavailable` | `tests/test_case_portfolios.py` |
| A missing edge between present records | `tests/test_example_citations.py` |
| A duplicate column label, impossible timestamp, or expired selected registry | `tests/test_extensions.py` |
| A path with `..`, a leading `/`, or a dot segment; a symlink; a manifest over 64 KiB; more than 64 files; a manifest that lists itself; a non-canonical or duplicate-key manifest; a wrong format string; a scope that differs from a column's registry | `tests/test_extensions.py` |

## Relation to existing receipts

| Fixture | Checked evidence | Manifest support |
| --- | --- | --- |
| Harbor project | [Citation evidence](../../examples/project/citation-evidence.json) and [snapshot pins](../../examples/project/codes.json) | Separate citation replay |
| Harbor supplement | [Export receipt](../../examples/supplement/receipt.json) | Separate byte and snapshot replay |
| Workshop, Archive, Seed Library | [Case receipts](../../examples/case_portfolios/README.md) | `manifest.from_receipt` builds a manifest for each emitted bundle |
| Manuscript heading index | [Heading index](../../examples/heading-index/heading-index.json) | Separate document and heading replay |

The source-level checks live with the examples. Package-level adoption would require a second consumer outside this repository. [Shared example helpers](../../examples/_common/README.md)
