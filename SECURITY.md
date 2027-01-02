# Security policy

CallSigner parses untrusted envelopes and validates untrusted JSON snapshots. Its
assurance boundaries are documented in [design and assurance](docs/design-decisions.md)
and [trust boundaries and disclosure](docs/research/trust-and-disclosure.md).
Please report suspected vulnerabilities privately so a fix can be prepared before
the details are public.

## Supported versions

The current 1.0.x release line receives security fixes. Older pre-release
versions are not supported. The version is reported by `callsigner --version`
and by `callsigner.__version__`.

## In scope

- The installed package in `src/callsigner/`: codec derivation, envelope
  decoding, checksums, registry admission and lookup, project graphs, portfolio
  export and handoff verification, the CLI, and the bundled JSON Schemas.
- The source gates and build backends shipped in the source distribution
  (`scripts/`, `src/_callsigner_sdist.py`, `src/_callsigner_wheel.py`).

`experiments/` is research code. It ships in the source distribution but not in
the wheel, and the package never imports it. Reports about it are welcome, but
it has no production security guarantee. For example, the Ed25519 implementation
under `experiments/signing/` is a test-vector-only prototype, and the
alternatives under `experiments/lookup/` are measurement variants.

## How to report

Open a private [GitHub Security Advisory](https://github.com/docxology/CallSigner/security/advisories/new).
Include the affected version or commit, the component, a minimal reproduction,
the observed impact, and any suggested mitigation. Do not include real seeds or
private registry content.

If the advisory form is unavailable, email Daniel@ActiveInference.Institute —
the monitored private fallback contact in the [organization-wide security
policy](https://github.com/docxology/.github/blob/main/SECURITY.md) — instead.
Do not open a public issue or include vulnerability details in a public channel;
we will arrange a private channel from there.

## What to expect

We aim to acknowledge a report within five business days and to agree on a
disclosure timeline with the reporter. We will credit reporters who want credit,
and we will publish a fixed release note once a fix is available.

## Trust model reminders

The CallSigner checksum is a public transcription check, not an authentication
mechanism. Registry membership, graph resolution, and snapshot pins are local
checks against caller-supplied data. `verify_export` verifies exact file bytes
against digests the caller obtains through a trusted channel; it does not
establish provenance or counterparty identity. Seed custody, package trust,
distribution authenticity, and live authentication belong to the surrounding
application. [Protocol](docs/protocol.md) · [Portfolio export](docs/portfolio-export.md) ·
[Design and assurance](docs/design-decisions.md)
