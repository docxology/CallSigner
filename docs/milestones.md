# Milestone and requirement map

M0 is the Python codec, local registry, schema, independent vectors, adversarial tests, and reproducible methods manuscript. The original draft's product and research goals remain later milestones where noted.

| Draft requirement | M0 evidence or boundary |
| --- | --- |
| FR-1 encrypted vault | Deferred; no encrypted file format, SQLite store, unlock, or GUI. |
| FR-2 surfaces | Proquint, z-base-32, and fixed experimental emoji16-v1. Other surfaces deferred. |
| FR-3 pure expansion | Deterministic lookup against an explicit immutable snapshot digest. SemVer alone is insufficient. |
| FR-4 epoch/checksum | Implemented in the strict custom envelope and covered by mutation tests. |
| FR-5 signed updates | Deferred. Local update comparison and digest pinning do not supply signatures or persistent rollback protection. |
| FR-6 lossy collision checks | Lossy issuance deferred. Exact duplicate bindings are rejected. |
| FR-7 mnemonic recovery | Deferred; a future seed mnemonic cannot replace backups of independent metadata. |
| FR-8 offline operation | Codec, registry, CLI, oracle, and tests require no network. Development dependency installation is separate. |
| FR-9 signed JSON / CSV | Canonical local JSON only. Signing, vault import/export, and CSV deferred. |
| FR-10 MCP | Deferred until the core contract is stable. |

M1 should begin with a reviewed encrypted-backup and recovery contract, including secret lifecycle and authenticated metadata. M2 should use an actual signed-update implementation and retained rollback state. M3 can introduce Rust/FFI and additional rendering integrations using these same vectors. Learned compression remains advisory and outside identity resolution.

Human-factor claims, field safety, regulatory certification, spoofing resistance of an authenticated communication session, and production key handling have not been established by a software conformance suite. The manuscript separates those research questions from implemented checks.
