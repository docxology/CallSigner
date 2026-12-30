# CallSigner development

Read `docs/protocol.md`, `docs/registry-format.md`, or `docs/project-graph.md` for the contract affected by a change. Keep the contract, vectors, tests, and manuscript aligned. Preserve version 1 derivation bytes and canonical registry and graph identities.

The codec must remain deterministic, strict, bounded, offline, and independent of a registry or clock. Distinguish checksum validity, shared-secret derivation verification, local registry membership, signed distribution, and counterparty authentication. Do not add normalization, fallback guesses, imported dictionaries, silent remapping, real test secrets, or security claims unsupported by the implementation.

Run the complete project gate in `docs/testing.md` for protocol changes. The independent vector generator must not import `callsigner`. Keep generated artifacts in ignored `build/` and preserve source/runtime bindings for measurements and manuscript renders. The template renderer consumes a clean pinned scratch `docxology/template` checkout; never alter its tracked sources or the canonical template checkout. Its disposable project and offline dependency copies belong in explicitly ignored scratch runtime locations under the template execution lease.

Never force-push, move published tags, or bypass failing checks. Keep the software version and the published paper citation distinct as described in [Versioning and releases](docs/guides/versioning-and-releases.md).

Use an isolated Git worktree, declare the intended command and resources, and run bounded child-process gates offline. Check ownership before integration or publication. Never bypass those controls, restart another task, or remove active locks. Do not retain raw logs, environment dumps, seed material, or virtual environments in the Git index.

`experiments/` holds research code that the package never imports. `Registry.expand_decoded` is the single exact lookup and the oracle for every alternative; read `docs/lookup-invariants.md` before changing a resolver. Measured numbers enter docs and the manuscript only through `scripts/generate_lookup_evidence.py` from the tracked receipt, and its `--check` mode is a source gate. Every other number in the manuscript enters through a template in `scripts/templates/` and a value module in `scripts/manuscript_values/`; edit those, never a generated `manuscript/<section>.md`, and keep `scripts/generate_manuscript.py --check` and `tests/test_manuscript_values.py` green.
