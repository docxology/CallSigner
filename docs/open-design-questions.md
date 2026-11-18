# Original design questions: M0 resolution

All six questions raised during repository initialization now have explicit M0 decisions in [design decisions](design-decisions.md), a [normative wire contract](m0-protocol.md), and a [registry contract](registry-format.md). The original proposal remains unchanged in [specification-v1.0-draft.md](specification-v1.0-draft.md).

The resolved questions were verification authority, derivation versus rendering, collision handling, exact wire format, seed recovery scope, readback versus authentication, and executable examples. M0 does not implement speculative security mechanisms to close these questions: it narrows each guarantee to what the reference actually enforces.

Open later-milestone work includes encrypted-vault and backup design, genuine signed registry distribution with rollback state, authorization for seed/epoch rotation, a fresh challenge protocol if authentication is desired, licensed corpus ingestion, accessible rendering and human transcription studies, lossy collision policies, and Rust/MCP implementations. See the [milestone map](milestones.md).
