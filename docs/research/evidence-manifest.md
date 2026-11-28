# Proposal: a portable portfolio evidence manifest

Status: implemented at example level. `examples/_common/evidence-manifest-v1.schema.json` is the schema and `examples/_common/manifest.py` builds a manifest from a standalone receipt and verifies one against a bundle directory. Version 1 exports are unchanged, and no package API is added.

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

This is the shape of the existing `callsigner-standalone-example-v1` receipts with a general name and an `inputs` block. `manifest.from_receipt` restates a receipt and its export in this form. The three standalone cases in `examples/case_portfolios/` are the reference bundles: emit one with `replay.py <case> --emit DIR`, and the files it writes verify against the manifest built from its receipt.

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

| Fixture | Receipt today | Under this proposal |
| --- | --- | --- |
| Harbor project | `examples/project/citation-evidence.json` plus `codes.json` | The citation block and pins; no export |
| Harbor supplement | `examples/supplement/receipt.json` | Three manifests, one per export |
| Workshop, Archive, Seed Library | `receipt.json` per case | Already this shape |
| Manuscript heading index | `heading-index.json` | Out of scope: it indexes headings, with no citation |

No package API is proposed. The shared checks live in `examples/_common/`. A package-level verifier would be justified by a second consumer outside this repository.
