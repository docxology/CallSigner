# Proposal: a portable portfolio evidence manifest

Status: proposal. Version 1 exports are unchanged. The worked examples already ship per-fixture receipts. This proposal names their common shape so that a bundle can be checked by one verifier.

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

This is the shape of the existing `callsigner-standalone-example-v1` receipts with a general name. The three standalone cases are valid bundles today: `examples/case_portfolios/{workshop,archive,seedbank}/receipt.json` with the files `replay.py --emit` writes.

## Rules

- **Paths** are relative, use `/`, and contain no `..`, no leading `/`, and no symlinks. A verifier resolves each path inside the bundle directory and refuses anything that escapes it.
- **Limits.** The manifest is at most 64 KiB. A bundle lists at most 64 files. Each registry and graph keeps its own package limit. Documents are at most 1 MiB each.
- **Canonical form.** Sorted keys, compact separators, UTF-8, no trailing newline in the digested form.
- **Self-reference.** The manifest lists every file except itself.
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

A verifier therefore rechecks the last four for every view. The standalone cases show this: the same citation is `verified` in one column and `unavailable` in another.

## Failure vectors

`tests/test_case_portfolios.py` and `tests/test_example_citations.py` exercise these on the checked bundles: a changed document byte, a locator that names no heading, a quotation absent from the cited section, a link that points elsewhere, a registry pin that does not match, a graph bound to another registry, a missing typed record (reported as `unavailable`), a missing edge between present records (a fixture error), and an emitted directory that differs from the checked one by one byte.

## Relation to existing receipts

| Fixture | Receipt today | Under this proposal |
| --- | --- | --- |
| Harbor project | `examples/project/citation-evidence.json` plus `codes.json` | The citation block and pins; no export |
| Harbor supplement | `examples/supplement/receipt.json` | Three manifests, one per export |
| Workshop, Archive, Seed Library | `receipt.json` per case | Already this shape |
| Manuscript heading index | `heading-index.json` | Out of scope: it indexes headings, with no citation |

No package API is proposed. The shared checks live in `examples/_common/`. A package-level verifier would be justified by a second consumer outside this repository.
