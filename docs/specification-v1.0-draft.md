# CallSigner — Total Specification v1.0 (Draft)

**Status:** Proposed | **Authors:** D.A. Friedman / Perplexity research | **Date:** 2026-11-17 | **Keywords:** semantic compression, callsign, petname system, versioned registry, cognitive security

**One-paragraph abstract:** CallSigner is an offline-first, KeePassXC-class vault for *identity↔callsign↔compressed-code* mappings. It binds one canonical identity to multiple human-usable surfaces (uncompressed callsign, pronounceable proquint, emoji string, phonetic spelling, Base32 shortcode), derives codes deterministically via keyed HMAC so they are verifiable without the registry but forgeable only with a seed, resolves all expansion through signed, semantically versioned lookup tables (TUF-style), and treats expansion as a precision-weighted inference with an ATC-readback challenge loop. No equivalent exists; all components have proven open-source precedents.

***

## 1. Scope, Requirements, and Use Cases

### 1.1 Problem statement

Every operational domain — aviation, amateur radio, mesh networking, incident response, gaming, and increasingly AI-agent messaging — maintains human-callable identifiers ("callsigns") that are (a) too long for constrained channels, (b) inconsistently abbreviated, (c) spoofable, and (d) resolved against lookup tables that are versioned informally if at all. Aviation solved this ad hoc: FAA JO 7110.65 §2-4-9 permits controllers to abbreviate a U.S. civil aircraft's identification to its prefix plus the **last three characters after communications are established**, while explicitly forbidding abbreviation of similar-sounding identifications ; ICAO Doc 8585 maintains the authoritative three-letter-designator↔telephony table (e.g., AAL ↔ "AMERICAN") with rules requiring designators to be distinct, dissimilar, and pronounceable in at least one of four languages . A recent SESAR callsign-recognition paper reports consulting a list of **7,742 airlines** for ICAO expansion — a production semantic lookup table at scale . Nothing generalizes any of this beyond aviation.

### 1.2 Goals and non-goals

**Goals (v1.0):**
- Single-identity, multi-surface callsign management in an encrypted local vault.
- Lossless, lossy, and advisory-learned compression modes with explicit fidelity guarantees.
- Deterministic code derivation: registry holders can *verify* codes; only seed holders can *mint* them.
- Signed, semver-versioned semantic registries with rollback protection.
- Channel-adaptive rendering (voice, text, print, morse, QR).
- Machine interface via CLI and MCP server.

**Non-goals (v1.0):** global consensus naming (this is a petname system, not a DNS replacement); radio regulatory compliance (validation of amateur allocations is advisory linting, not legal certification); real-time LLM compression in the trust path (per research showing semantic preservation does not guarantee stable downstream behavior, learned modes are advisory-only) .

### 1.3 Glossary

| Term | Definition |
|---|---|
| Canonical ID | 128-bit UUIDv7 binding an entity (person, node, aircraft, agent) |
| Uncompressed callsign | Full human surface, e.g. `COGSEC-4412-DELNORTE` |
| Compressed code | Short surface derived/assigned: `mabiv-gibot`, `🐝📡🧭` |
| Surface | Any rendering of the identity in a specific alphabet |
| Registry | Signed, versioned table mapping codes↔meanings (semantic corpora) |
| Seed | 256-bit HMAC namespace secret; vault's crown jewel |
| Epoch | Monotonic registry version identifier embedded in code derivation |
| Readback | Challenge-response verification exchange, borrowed from ATC procedure |

### 1.4 Personas and use cases

- **Amateur radio operator** (your context): vault of club members; compressed forms for contest logging and FT8 digital modes; QRZ/callook lookup integration via callsignlookuptools; phonetic/morse surfaces for HF.
- **Mesh/SAR team lead**: Meshtastic/ATAK channels demand 200-character discipline; channel-adaptive compression picks the densest surface the medium tolerates.
- **Cognitive-security researcher**: instrumented registry diffs and spoof-detection telemetry — the callsign field of ADS-B telemetry is unauthenticated self-reported data, and spoofing is documented practice (C4ADS, *Above Us Only Stars*) .
- **AI-agent operator**: MCP-native callsign resolution so agents exchange cheap compressed tokens and expand only at trust boundaries, complementing callsign-im's agent @handle network.
- **Simulator/virtual airline community**: correct Doc-8585-style designator hygiene with collision linting before anyone gets confused on frequency.

### 1.5 Functional requirements

- **FR-1** Create, edit, lock, and group identity records in a local encrypted vault.
- **FR-2** Render any identity into at least: uncompressed callsign, proquint, z-base-32, emoji, ICAO phonetic, and morse surfaces.
- **FR-3** `expand(code)` MUST be a pure function of `(code, registry_version)`; identical inputs MUST yield identical outputs.
- **FR-4** Codes MUST carry or imply registry epoch and a Bech32-style checksum .
- **FR-5** Registry updates MUST be signature-verified with threshold keys, expiry dates, and monotonic version rejection. [theupdateframework](https://theupdateframework.io/docs/security/)
- **FR-6** Lossy compression MUST run pre-issuance collision checks (phonetic distance over the registry) and refuse homoglyph-adjacent codes.
- **FR-7** Vault recovery via 24-word BIP-39 mnemonic. [theupdateframework.github](https://theupdateframework.github.io/specification/latest/)
- **FR-8** Full offline operation; network used only for optional registry sync.
- **FR-9** Export/import (signed JSON, CSV); deterministic vault serialization.
- **FR-10** MCP server exposing `compress`, `expand`, `verify`, `diff_registry`.

### 1.6 Non-functional requirements

- Unlock latency < 200 ms warm (Argon2id tuned to ~1 s cold).
- `expand()` p99 < 1 ms for a 100k-entry registry (in-memory prefix trie).
- Registry artifacts ≤ 5 MB per epoch; delta updates ≤ 100 KB.
- Rust core with FFI bindings; Python reference implementation permitted.
- Zero telemetry by default.

***

## 2. Architecture

### 2.1 Layer diagram

```
┌──────────────────────────────────────────────────────────┐
│ SURFACES  CLI · GUI (KeePassXC-style) · MCP server · QR  │
├──────────────────────────────────────────────────────────┤
│ VAULT     Argon2id KDF · XChaCha20-Poly1305 · SQLite     │
│           · BIP-39 mnemonic recovery · minisign sync     │
├──────────────────────────────────────────────────────────┤
│ CODEC     lossless HMAC renderer · lossy phonetic mode   │
│           · learned (advisory) mode · readback protocol  │
├──────────────────────────────────────────────────────────┤
│ REGISTRY  signed semver corpora · TUF roles · CAS store  │
│           (emoji/emojilib · ham prefixes · airline 3LD   │
│            · collision blacklist · deprecation ledger)   │
├──────────────────────────────────────────────────────────┤
│ IDENTITY  canonical UUIDv7 · key-tier anchor             │
└──────────────────────────────────────────────────────────┘
```

### 2.2 Data model (entity relationships)

```
Identity 1──* Surface          (alphabet, value, epoch, checksum)
Identity 1──1 CanonicalId      (uuidv7, canonical_uri)
Identity *──* Group            (tagging, KeePassXC-style)
Registry 1──* RegistryEntry    (code, meaning, metadata, tags, expiry)
Registry 1──1 Manifest         (semver, epoch, signatures, target hashes)
Vault 1──* Identity            (local store)
Vault 1──1 Seed                (hmac namespace secret, 256-bit)
```

This implements Stiegler's three-name discipline from petname theory: the compressed code is the *key* tier (global, secure), the uncompressed callsign is the *nickname* tier (global, memorable), and the vault-assigned petname is local and trust-scoped — with security depending on keys preventing forgery and petnames preventing mimicry .

### 2.3 Module decomposition

- `callsigner-core`: types, canonical IDs, HMAC codec, checksums, alphabet renderers.
- `callsigner-registry`: manifest parsing, TUF-style verification, trie index, diffing.
- `callsigner-vault`: crypto envelope, KDF, mnemonic, sync.
- `callsigner-cli`: user surface.
- `callsigner-mcp`: Model Context Protocol server (JSON-RPC).

***

## 3. Normative Formats and Algorithms

### 3.1 Canonical envelope

Every emitted code is an envelope: `cs1:<epoch>:<surface-char>:` — e.g. `cs1:7:v:mabiv-gibot` (voice-surface proquint, registry epoch 7) or `cs1:7:e:🐝📡🧭` (emoji). The epoch is bound into HMAC input (§3.2), so codes from different registry versions cannot be silently reinterpreted — the mix-and-match attack class TUF's snapshot role exists to defeat. [sesarju](https://www.sesarju.eu/sites/default/files/documents/sid/2025/papers/SIDs_2025_paper_103-final.pdf)

### 3.2 Lossless derivation (normative)

```
h = HMAC-SHA-256(seed, epoch || canonical_id)[0:16]   # 128-bit code value
render(h, surface)                                    # alphabet-specific
checksum = bech32_checksum(h, surface_tag)             # 30 bits, BCH
```

Two properties fall out. First, *verifiability without invertibility*: any registry holder re-computes the code for an identity and confirms it, but cannot map code→identity without the seed (registry iteration over 2¹²⁸ is infeasible; even a 48-bit lossy code has expected birthday-collision probability ~0.002% at 100k entries). Second, *determinism*: FR-3 holds because all inputs are explicit.

### 3.3 Alphabet renderers and entropy budget

| Surface | Bits/symbol | 32-bit ID | 64-bit ID | 128-bit ID | Precedent |
|---|---|---|---|---|---|
| Proquint (CVCVC) | 3.2/letter | 10 letters | 20 letters | 40 letters |  |
| Emoji (≈3,790 Unicode 15.1) | 11.89 | ≈3 | ≈6 | ≈11 |  |
| z-base-32 | 5.00 | 7 chars | 13 chars | 26 chars |  |
| Uppercase letter | 4.70 | 7 | 14 | 28 | — |
| Decimal digit | 3.32 | 10 | 20 | 39 | — |

Proquints encode 16 bits per pronounceable quintet over 16 unambiguous consonants and 4 vowels (`127.0.0.1 → lusab-babad`) , now an active IETF draft  with Python, Haskell, Elm, and R implementations . Emoji rendering selects from an emojilib-derived semantic cluster (keyword→emoji mapping aligned to CLDR) , optionally ranked for distinctiveness so `🐝📡🧭` (bee, satellite, compass) is preferred over visually confusable sequences — the emoji-compress dictionary mode demonstrated that emoji coding with shipped lookup dictionaries is practical . All renderers MUST exclude confusable code points, following the design rationale of Bech32 (which drops `1`, `b`, `i`, `o`) .

### 3.4 Lossy semantic mode (normative)

Lossy compression implements the FAA rule generalized: after a trust-establishing exchange, an identity may be abbreviated to `prefix + last 3 characters`, but the compressor MUST first verify, over the entire live registry, that (a) no other active identity's phonetic key (Double Metaphone) is within Levenshtein distance 1, and (b) no homoglyph-substituted variant collides. This operationalizes ICAO's "distinct and dissimilar" designator rule  and the FAA's similar-sounding prohibition . Output carries an ambiguity score; anything above threshold refuses compression and falls back to the full surface.

### 3.5 Learned mode (advisory)

Optional LLMLingua-style compression of descriptive metadata (roles, affiliations, free text) into short tags . Because current evidence shows high semantic preservation does not ensure stable downstream behavior — compression failures track information omission, with structured/numerical content most fragile  — learned output is tagged `advisory=true` and never gates identity resolution.

### 3.6 Registry schema and versioning

```json
{
  "registry": "cogsec-core",
  "version": "1.4.0", "epoch": 7,
  "parent": "sha256:9b2c…", 
  "generated": "2026-11-17T08:00:00Z",
  "expires": "2027-11-17T00:00:00Z",
  "corpora": {
    "emoji": {"source": "emojilib@cldr18", "entries": 3790},
    "airline3ld": {"source": "doc8585-mirror", "entries": 7742},
    "hamprefix": {"source": "cty.dat", "entries": 401}
  },
  "collisions": ["mabik", "mabib"],
  "deprecations": [{"code": "gibat", "reason": "confusable", "since": "1.3.2"}],
  "entries": [{"code": "mabiv", "meaning": "urn:cogsec:node:4412",
               "surface_ref": "cs1:7", "tags": ["core"], "expires": null}]
}
```

Distribution follows TUF: Root/Targets/Snapshot/Timestamp roles with independent keys and signature thresholds, signed expiry dates, monotonic version numbers against rollback, snapshot metadata against mix-and-match, and recorded file lengths against endless-data attacks. Semver for compatibility signaling; content-addressed storage (IPFS-CAS optional) for immutable history. [theupdateframework](https://theupdateframework.io/docs/security/)

### 3.7 Vault format

SQLite database encrypted at the file level: Argon2id (memory 64 MiB, t=3, p=1) deriving an XChaCha20-Poly1305 key; envelope header records KDF params for forward-compatible re-tuning. Sync ships vault deltas as minisign-signed bundles. Recovery: the 256-bit seed is the only irreplaceable secret and is exported as a 24-word BIP-39 mnemonic (2,048-word list; the mnemonic deterministically re-derives all derived material). Note the KeePassXC analogy holds tightly here: the mnemonic is the master key, everything else is recomputable. [theupdateframework.github](https://theupdateframework.github.io/specification/latest/)

### 3.8 CLI specification

```
callsigner new [--group X] [--surface proquint,emoji]   # create identity
callsigner compress <id> --surface emoji --mode lossless
callsigner expand cs1:7:e:🐝📡🧭 [--registry 1.4.0]
callsigner verify <id> <code>                           # recompute & compare
callsigner readback <id>                                # emit ICAO phonetic + challenge
callsigner registry list|diff|update|lint               # TUF-verified operations
callsigner mnemonic export|restore
callsigner mcp serve                                    # MCP server
```

### 3.9 Readback protocol

`expand()` on a low-precision or lossy code returns a ranked posterior with precision scores rather than a silent guess. Consumers MUST run readback: present the top candidate's phonetic surface to the counterparty, receive the code back, and confirm equality — a formalization of the ATC readback requirement that exists precisely because abbreviations cause missed calls and wrong-instruction errors . In active-inference terms: expansion is posterior inference under the registry-as-generative-model; compression ratio trades against expected free energy of misidentification; surprise (failed verification) drives an active policy (challenge or refuse resolution). The FAA's channel-conditional abbreviation rule  is recovered as precision-modulated selection of lower-compression surfaces in noisy channels.

***

## 4. Threat Model and Security Analysis

### 4.1 Attack surface and mitigations

| Attack | Vector | Mitigation (normative) |
|---|---|---|
| Callsign spoofing | Self-reported identifier fields (ADS-B callsign is unauthenticated telemetry; documented spoofing of platform callsigns)  | Codes are HMAC-derived: third parties cannot mint valid ones; `verify` recomputes locally |
| Mimicry/squatting | Near-identical callsign chosen to ride trust | Pre-issuance phonetic-distance + homoglyph lint over registry  |
| Registry poisoning | Malicious lookup-table version remaps codes | TUF threshold signatures, expiry, snapshot consistency  [theupdateframework](https://theupdateframework.io/docs/security/) |
| Rollback | Old registry resurrects deprecated meanings | Monotonic epoch in envelope + client-side version floor  [sesarju](https://www.sesarju.eu/sites/default/files/documents/sid/2025/papers/SIDs_2025_paper_103-final.pdf) |
| Mix-and-match | Splice corpora from different epochs | Epoch bound into HMAC input; snapshot hashes  [datatracker.ietf](https://datatracker.ietf.org/doc/draft-rayner-proquint/01/) |
| Endless data | Oversized registry attack | Signed length metadata caps downloads  [sesarju](https://www.sesarju.eu/sites/default/files/documents/sid/2025/papers/SIDs_2025_paper_103-final.pdf) |
| Vault theft | Stolen database file | Argon2id + authenticated encryption |
| Seed compromise | Stolen mnemonic | Seed is offline-cold by default; registry does not contain seeds; rotation procedure re-mints all codes with new epoch |
| Lossy ambiguity | Two identities share compressed form | Ambiguity score gate; readback mandatory below threshold |
| Homoglyph substitution | Cyrillic 'а' vs Latin 'a' | Confusable-free alphabets (proquint consonant set, Bech32 exclusions)  |

### 4.2 Lessons imported from ICAO's 24-bit addressing

The ICAO Mode S address system is the largest deployed "compressed callsign" infrastructure and its failure modes are instructive: addresses must never be assigned to more than one aircraft and each aircraft gets exactly one address that shall not be changed during flight; all-zeros and all-ones addresses are forbidden; states receive blocks defined by prefix bit patterns (sizes 1,048,576 down to 1,024) — hierarchical namespace allocation; and military users deliberately *rotate* addresses to conceal airframe identity, but duplicates jeopardize safety and ATM efficiency. CallSigner adopts the first three as normative (uniqueness invariants, reserved values, prefix-block namespace delegation) and treats the fourth as a designed-for capability rather than a hack: seed rotation *is* callsign rotation, with re-minting and deprecation ledgers making the concealment auditable — the capability ICAO military practice achieves informally, made explicit and version-tracked. [arxiv](https://arxiv.org/html/0901.4016)

### 4.3 Cognitive-security evaluation plan

Metrics to publish per release: confusion rate (wrong-identity expansion under noise injection), spoof success rate (attacker without seed producing an accepted code — target: cryptographically bounded, 2⁻¹²⁸), homoglyph attack detection coverage (Unicode confusables corpus), registry-diff surprise audit (semantic drift between epochs), and human factors: transcription error rate for each surface (proquint vs Base32 vs emoji), following z-base-32's human-usability design intent .

***

## 5. Roadmap, Testing, Licensing, and Research Program

### 5.1 Milestones

- **M0 (2 weeks):** Registry format + reference Python codec (`proquint` PyPI , `unishox2` bindings , Bech32 , Metaphone). Deterministic test vectors published.
- **M1 (6 weeks):** Encrypted vault + CLI + BIP-39 recovery; emojilib-derived emoji corpus ; ham-prefix corpus via callsign-regex-derived data.
- **M2 (10 weeks):** TUF-signed registry distribution, CAS mirroring, `diff` tooling; MCP server.
- **M3 (14 weeks):** Rust core rewrite with FFI; QRZ/callook integration via callsignlookuptools; morse/phonetic surfaces.
- **M4 (research):** Active-inference formalization (expansion as variational inference over the registry; precision-weighted channel adaptation); learned-mode eval harness against LLMLingua baselines  with the semantic-preservation-vs-behavior caveat as a first-class evaluation axis .

### 5.2 Normative test vectors (illustrative)

```
seed     = BIP39("abandon … zoo")            # test vector seed
epoch    = 1
identity = 00000000-0000-0000-0000-000000004412
h        = HMAC-SHA-256(seed, 0x01 || id)[0:16]
render(proquint) → "mabiv-gibot"             # 128-bit, 2 quintets× … 8 quintets for full
render(emoji)    → "🐝📡🧭" (cluster: hymenoptera/signal/navigation)
checksum         → bech32(h, "cs")
expand("cs1:7:v:mabiv-gibot") → urn:cogsec:node:4412 (precision 1.00)
expand("cs1:7:v:mabiv-gibo?") → top-2 posterior (precision 0.62) → READBACK REQUIRED
```

### 5.3 Composition inventory (build on, don't rebuild)

proquint implementations (C/Python/Elm/Haskell/R) ; emojilib keyword data ; emoji-compress's dictionary-mode precedent ; Unishox2 for short-string byte compression where raw binary surfaces are needed ; z-base-32  and Bech32 ; callsign-regex corpora [github: ge0rg/callsign-regex]; callsignlookuptools for QRZ integration [github: miaowware/callsignlookuptools]; P25 precedent in CallsignSysId for closed-domain callsign codecs [github: gatekeep/CallsignSysId]; petname theory and implementations ; TUF specification; BIP-39. Branding note: the CallSigner name is commercially occupied by a branded-calling authentication SaaS  — recommended clearable alternatives remain **Semio** (semiochemical/semantic duality), **Callsigil**, **Quinter**, **Waggle**, or **Morpho**. [datatracker.ietf](https://datatracker.ietf.org/doc/draft-rayner-proquint/01/)

### 5.4 License and governance

MPL-2.0 for the core (file-level copyleft, KeePassXC-compatible ecosystem norms); CC-BY-4.0 for registry corpora; registries under a multi-signature governance model mirroring TUF role separation so no single maintainer can rewrite meaning silently. [sesarju](https://www.sesarju.eu/sites/default/files/documents/sid/2025/papers/SIDs_2025_paper_103-final.pdf)

### 5.5 Open research questions

First, can the readback loop be formalized as expected-free-energy minimization, yielding an optimal *when-to-compress* policy (the FAA's rule as an instance)? Second, what is the empirical per-surface transcription fidelity ranking for emoji vs proquint vs Base32 at matched entropy — no published study covers emoji identifiers specifically? Third, can registry-epoch diffing quantify "semantic drift" between compressed namespaces over time, giving cognitive security a measurable instrument ? Fourth, can the stigmergic model — decentralized, environment-persisted lookup updates, pheromone-blend-style — outperform TUF's hierarchical roles for mesh deployments where no online timestamp authority exists?

***

The spec above is self-contained and buildable from M0 today. If you want it as a formatted PDF specification document, or want me to scaffold the M0 repo (registry JSON Schema, codec module, and test-vector generator) under your GitHub account, say the word and which language you want first.