# CallSigner

An offline-first vault for identity, callsign, and compressed-code mappings, with multiple human-readable surfaces and versioned semantic registries.

**Status:** Proposed design. This repository contains the original v1.0 draft specification and planning notes; implementation has not started. The draft includes illustrative algorithms and examples that require design decisions and validation before they become implementation contracts.

## Start here

- [Total specification v1.0 (draft)](docs/specification-v1.0-draft.md) — the supplied proposal, preserved verbatim.
- [Open design questions](docs/open-design-questions.md) — decisions to resolve before implementing the codec or vault.

## Planned components

- `callsigner-core`: identity types, derivation, checksums, and surface renderers.
- `callsigner-registry`: versioned manifests, signatures, lookup, and diffs.
- `callsigner-vault`: encrypted local storage and recovery.
- `callsigner-cli`: command-line interface.
- `callsigner-mcp`: machine interface.

The proposal begins with an M0 Python reference codec and registry format, then progresses to an encrypted vault, registry distribution, MCP, and a Rust core. These are planned milestones, not available features.

## First milestone

Resolve the [open design questions](docs/open-design-questions.md), specify the wire format and registry schema, and publish executable deterministic test vectors before implementing the reference codec.

## Documentation smoke check

For this documentation-only bootstrap, verify that both documents linked above exist, the original specification matches the supplied source byte-for-byte, the initial commit contains only the README, the two documents, and `.gitignore`, and authored files pass `git diff --cached --check -- . ":(exclude)docs/specification-v1.0-draft.md"`. The original draft retains its source whitespace and is checked by exact content comparison. No runtime or CI checks are configured yet.

## Licensing

The draft proposes MPL-2.0 for future core code and CC-BY-4.0 for registry corpora. Those choices remain proposed; this bootstrap adds no license grant. Check upstream data licenses before importing any corpora.
