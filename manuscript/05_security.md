# Security method and operating assumptions

The threat-modeling exercise distinguishes attacker-controlled data from authority held by the operator. Likely inputs include arbitrary envelopes, registry JSON, claimed version labels, and CLI arguments. Relevant assets are namespace seed secrecy, identity-binding integrity, a consumer's selected snapshot, and the availability of a local process handling bounded inputs. The local operator, interpreter, imported dependencies, and the repository build tools are trusted in the reference deployment. Compromise of that entire authority is outside the parser's defensive boundary.

| Boundary | Plausible attack | M0 control and limit |
|---|---|---|
| Text to envelope | Noncanonical aliases, malformed separators, unsupported tags, or oversized text | Strict grammar, bounded inputs, canonical decode; no guessing |
| Context to derivation | Ambiguous byte concatenation or an unintended namespace/epoch | Length framing, fixed widths, domain separation, explicit context |
| Registry bytes to records | Duplicate JSON keys, non-finite values, duplicate identity bindings, or oversized input | Strict parser, schema, cross-record uniqueness and size/count ceilings |
| Version label to selected data | Different data presented under the same semantic version | Exact snapshot digest selection; authenticity still belongs to the caller |
| Historical data to live decision | Expired data accepted as current or a prior epoch substituted | Explicit freshness and transition checks; no persistent anti-rollback service |
| Static code to human trust | Replayed code or fresh checksum interpreted as a live identity proof | Separate named results and documented non-authentication boundary |
| Source to paper | Stale test counts, changed code, dirty renderer, or stale PDF reused | Clean source/pin preflight, hashes before and after, new output directory and receipt |

These are threat scenarios and design controls, not a list of independently validated vulnerabilities. The separate repository threat model provides source-backed architecture evidence and severity calibration. Passing unit tests does not convert a scenario table into an independent security audit.

The seed is supplied only where derivation or keyed comparison is requested. A library cannot guarantee erasure of all Python object copies, interpreter temporaries, process snapshots, swap, or a caller's logs. A CLI must avoid placing real seeds in command history or ordinary diagnostics and should prefer a controlled input channel or protected file. The reference must not log seed bytes in test failures or retained receipts. Committed vectors use explicitly public test keys and never operational secrets.

An attacker who can replace a registry and persuade a consumer to trust its new digest can choose the table the consumer uses. Hashing that table does not prevent the substitution. Likewise, an attacker who learns a valid static code can repeat it. The resulting risk is not addressed by a stronger checksum. Applications must not reuse a successful decode or membership result as an authorization capability unless they separately define and enforce that capability.

Reserved values and duplicate checks have narrow roles. They make special-value behavior explicit and prevent one accepted snapshot from containing ambiguous bindings. They do not protect every possible distributed issuance workflow. Multiple writers, stale snapshots, and race-free publication need coordination outside the single immutable snapshot object.

M0's pure lookup method minimizes ambient state, but purity does not imply privacy. A registry is an explicit mapping that its holder can inspect. Callsigns and UUIDv7 values may be identifying metadata. Future encrypted storage must address who can read the registry, which fields leak while locked, how backups are authenticated, and how seed rotation interacts with historical disclosure. Those questions are deferred, not answered by the local-only execution model.
