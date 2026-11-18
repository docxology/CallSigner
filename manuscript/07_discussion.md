# Interpretation and deployment

## Relationship to the literature

CallSigner couples deterministic representation with selection of local data. [@tbl:scholarly-boundaries] names the external technique at each boundary and the corresponding local contract.

| Source | Imported idea | CallSigner contract |
|---|---|---|
| HMAC [@bellare1996; @bellare2006; @rfc2104] | A keyed function over agreed bytes | Explicit context frame and 128-bit derivation value |
| Proquints and z-base-32 [@proquint; @zbase32] | Human-facing reversible alphabets | Three exact representations of a scoped envelope |
| Bech32m [@bech32m] | Public polynomial checksum | Canonical envelope and defined checksum input |
| JSON canonicalization and hash naming [@rfc8785; @rfc6920] | Deterministic encoding and content references | Canonical bytes of a closed data model and independent digest selection |
| Web Linking and PROV-DM [@rfc8288; @prov2013] | Typed relationships and attribution vocabulary | A local graph joined on UUIDs with scoped endpoint constraints |
| Lattice fixed points [@tarski1955] | Closure under an increasing operator | A finite least roster for a requested set of members |
| Quantitative information flow [@shannon1948; @smith2009] | Observation classes and measures of uncertainty | Explicit catalogue, prior, and report for portfolio comparisons |
| End-to-end design [@saltzer1984] | Place application-level decisions where the policy and evidence are available | Decode, derive, select, resolve, then apply the caller's policy |
| The Update Framework [@tuf] | Publisher roles, release metadata, and update verification | Explicit interface for a caller that obtains a pin and evaluation time through its own trusted channel |

: Scholarly sources organized by the protocol decision they inform. The CallSigner column defines the scope evaluated by this manuscript. {#tbl:scholarly-boundaries}

The API boundary implements an end-to-end distinction from [@saltzer1984]. A local component can check its bytes and report a lookup. The receiving application can decide whether that lookup is sufficient to open a document, route a task, or authenticate a request. The application must possess its own evidence at that boundary. For example, the graph's `authored-by` relation is an assertion in selected data. A document service that treats it as access-control information must explicitly choose and authorize the source of that assertion.

## Channel choice and interpretation

The three encodings permit the caller to choose between ASCII length, pronounceable groups, and pictographic rendering. These are measurable representation properties. Human studies can control the encoded information and compare whole-code transcription time and error rates, including typography, language, noise, and assistive technology. The example and conformance suite establish implementation behavior for exact strings.

Registry and graph pins let two consumers recover the same interpretation when they share the same selected data and meet the same admission conditions. A project change can keep its identity and code while updating the graph digest. An application that records resolutions can store the envelope, pair of pins, and evaluation time to make that view reproducible. The deployment policy specifies the operator's digest source.

## Conclusion

A CallSigner envelope identifies a scoped 128-bit value. A selected registry assigns the value a UUID. A selected project graph assigns the UUID a typed record and relationships. Canonical encodings, explicit inputs, and strict local validators support deterministic interchange across these steps. The independent fixture and pinned render expose the exact conditions under which each result can be reproduced.
