# CallSigner development

Read `docs/protocol.md`, `docs/registry-format.md`, or `docs/project-graph.md` for the contract affected by a change. Keep the contract, vectors, tests, and manuscript aligned. Preserve version 1 derivation bytes and canonical registry and graph identities.

The codec must remain deterministic, strict, bounded, offline, and independent of a registry or clock. Distinguish checksum validity, shared-secret derivation verification, local registry membership, signed distribution, and counterparty authentication. Do not add normalization, fallback guesses, imported dictionaries, silent remapping, real test secrets, or security claims unsupported by the implementation.

Run the complete project gate in `docs/testing.md` for protocol changes. The independent vector generator must not import `callsigner`. Keep generated artifacts in ignored `build/` and preserve source/runtime bindings for measurements and manuscript renders. The template renderer consumes a clean pinned scratch `docxology/template` checkout; never alter its tracked sources or the canonical template checkout. Its disposable project and offline dependency copies belong in explicitly ignored scratch runtime locations under the template execution lease.

When this repository is managed by GitVault, follow its governing root instructions: use intent-governed launches, the qualified offline test runner for bounded child-process gates, and short repository leases for native Git integration/publication. Never bypass those controls, restart another task, or remove active locks. Do not retain raw logs, environment dumps, seed material, or virtual environments in the Git index.

`experiments/` holds research code that the package never imports. `Registry.expand_decoded` is the single exact lookup and the oracle for every alternative; read `docs/lookup-invariants.md` before changing a resolver. Measured numbers enter docs and the manuscript only through `scripts/generate_lookup_evidence.py` from the tracked receipt, and its `--check` mode is a source gate.
