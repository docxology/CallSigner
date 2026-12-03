# Command reference

Install CallSigner from a checkout, source archive, or wheel. Use `callsigner` or `python -m callsigner` with the same arguments. `--help` on any command shows its accepted flags. Use a checkout or unpacked source archive for the public fixture files below. [Distribution contents](testing.md#distribution-contents-and-smoke-check)

## Commands

The following synopsis uses uppercase placeholders. Square brackets denote optional arguments.

| Command | Required and optional inputs | Output |
| --- | --- | --- |
| `callsigner --version` | No input | Package version as text |
| `callsigner derive UUID` | `--seed-file PATH --namespace NAME --epoch N [--surface v\|b\|e]` | Code and seed-derived identifier assurance. The default surface is `v`. |
| `callsigner verify UUID CODE` | `--seed-file PATH --namespace NAME --epoch N` | Boolean `verified` for a static shared-secret derivation check. |
| `callsigner decode CODE` | One complete envelope | Namespace, epoch, surface, and lowercase hex `code_value`. A successful response includes `checksum_valid: true`. |
| `callsigner expand CODE` | `--registry FILE --sha256 PIN [--at UTC]` | Local identity binding, scope, registry version, and canonical registry digest. |
| `callsigner schema` | No input | Bundled registry JSON Schema. |
| `callsigner registry validate FILE` | `[--sha256 PIN] [--at UTC]` | Entry count, scope, version, canonical digest, freshness status, and `signature_verified: false`. |
| `callsigner registry canonicalize FILE` | `[--sha256 PIN]` | Canonical UTF-8 registry bytes without a final newline. |
| `callsigner registry diff OLD NEW` | `[--old-sha256 PIN] [--new-sha256 PIN] [--check-update]` | Added, removed and changed bindings, epoch-change indicator, and both snapshot identities. |
| `callsigner project schema` | No input | Bundled project graph JSON Schema. |
| `callsigner project canonicalize FILE` | `--registry FILE --sha256 PIN [--graph-sha256 PIN]` | Validated canonical UTF-8 graph bytes without a final newline. |
| `callsigner project validate` | `--registry FILE --sha256 PIN --graph FILE --graph-sha256 PIN [--at UTC]` | Record and relation counts, scope, and both canonical snapshot digests. |
| `callsigner project resolve CODE` | Same pinned inputs as `project validate` | Scope, both canonical snapshot digests, and a record with UUID, callsign, kind, title, and outgoing relations. A project result also includes all direct members. |
| `callsigner portfolio export SPEC.json` | `--output-dir NEW_DIRECTORY` | A new directory containing `portfolio.json` and `portfolio.png`. The UTC time and snapshot pins come from the specification. Stdout reports the exact output file digests and layout. |
| `callsigner portfolio verify DIRECTORY` | `--metadata-sha256 PIN --png-sha256 PIN` | Successful integrity check with `verified: true`, both exact file digests, and the reported dimensions and grid size. |

Supply the seed through `--seed-file`, the path to a regular file containing exactly 32 raw bytes. Hexadecimal and Base64 text require application-side conversion before writing a raw seed file. These commands accept canonical UUIDv7 strings, namespace strings matching `[a-z][a-z0-9-]{0,31}`, and positive epochs through 4,294,967,295. The surface parameters choose eight proquints (`v`), z-base-32 (`b`), or the fixed experimental emoji alphabet (`e`). Quote envelopes when using a shell, particularly the emoji surface. [Protocol](protocol.md)

## Pins and time

Snapshot pins are lowercase 64-digit SHA-256 digests of the **canonical** file content. Input whitespace and object key order can differ. Registry membership uses the registry pin, and graph membership also checks the graph's pin and its internal binding to that registry. `registry validate` can compute a registry digest from local content. That computation alone supplies no distribution authority. Select both expected digests through a trusted independent channel for a production lookup. [Registry canonicalization](registry-format.md) · [Graph canonicalization](project-graph.md)

Use `project canonicalize` with the selected registry pin to prepare a graph for distribution. Hash the exact output bytes with SHA-256 to obtain the graph digest before distributing it through your trusted channel. Supply `--graph-sha256` when you already have an expected graph pin. [Project graphs](project-graph.md)

`--at UTC` uses exactly `YYYY-MM-DDTHH:MM:SSZ`. `expand`, `project validate`, and `project resolve` use current UTC when the flag is omitted. `registry validate` checks freshness only if the flag is supplied. Canonicalization commands and `registry diff` do no freshness check. A snapshot is fresh over the half-open interval from its generated time through just before its expiry. `portfolio export` takes an explicit evaluation time from its specification. [Portfolio export](portfolio-export.md)

`registry diff` compares snapshots in the same namespace. Supply `--old-sha256` and `--new-sha256` to compare exact selected snapshots. With `--check-update`, the proposed pair must also pass the update rules. Use a diff to inspect changes before deciding whether to select or distribute a replacement. [Update policy](registry-format.md#snapshot-comparison-and-updates)

`portfolio verify` compares the **exact** bytes of `portfolio.json` and `portfolio.png` with independently obtained digests. It also checks that the metadata identifies the image. To reproduce the lookups at the recorded UTC instant, run `portfolio export` with the original specification and selected snapshots. [Verify a handoff](portfolio-export.md#verify-a-handoff)

## Exit status and streams

- `0` means success, including successful verification. Command results are JSON on standard output except version text, help, and the exact bytes emitted by the canonicalization commands.
- `1` means the top-level `verify` command completed with a negative result. Its standard output contains `"verified": false`. A malformed envelope also produces a negative verification when the trusted verification inputs are valid.
- `2` means a command usage or input failure. Command validation errors have an `error` name and a short `message` as JSON on standard error. Argument parsing can emit text usage instead.

A false `verify` result identifies a failed static comparison, while errors in the trusted seed, UUID, or expected scope use exit 2. `portfolio verify` uses exit 2 for a file or digest mismatch. `decode`, `verify`, `expand`, `project validate`, and `project resolve` report `counterparty_authenticated: false`. Registry and graph lookup errors include out-of-scope or missing values. In an export, graph and registry misses are data cells, so a successful output can include them. The surrounding application handles live counterparty authentication. [Assurance model](design-decisions.md)

## Inspect a registry

Run these commands from the checkout or source archive root with CallSigner installed.

~~~sh
callsigner registry validate examples/registry-v1.json
callsigner registry diff examples/registry-v1.json examples/registry-v1.json --check-update
~~~

Validation reports the public fixture's canonical digest and `freshness: "not-checked"` because no evaluation time was supplied. Comparing an identical snapshot passes the update rule and returns empty `added`, `removed`, and `changed` arrays. To compare snapshots selected elsewhere, supply their expected digests and inspect the changes before applying the surrounding application's update policy. [Snapshot updates](registry-format.md#snapshot-comparison-and-updates)

## Try a pinned graph lookup

The following public fixture pins identify the checked Harbor snapshots. The envelope resolves to the HARBOR project and its six direct member records.

~~~sh
callsigner project resolve cs1:harbor:7:b:trbp43qh6amskji5s6nqb6zwph:a55hh2 \
  --registry examples/project/registry.json \
  --sha256 7c9652fef694837b202245fd4af084580d243ed708bd104ecc0ed437f764578b \
  --graph examples/project/graph.json \
  --graph-sha256 3e9577aa550a7f2bd3651f183c59b5baf30d8c1d78e1acc8b2722341c49a2756 \
  --at 2026-11-17T12:00:00Z
~~~

[Full Harbor walkthrough](../examples/project/README.md) · [Worked portfolio exports](../examples/supplement/README.md)
