# Security method and operating assumptions

The unit of analysis is a boundary crossing. For each crossing, identify the input an adversary can alter, the authority that consumes it, and the asset at risk. The assets are seed confidentiality, identity-binding integrity, the consumer's selected snapshot, and availability of the local process. The operator, interpreter, imported dependencies, and build tools are within the trusted computing base for this deployment. The separation of inputs and decisions in [@tbl:security-boundaries] follows the fail-safe defaults and separation of privilege principles of [@saltzer1975].

| Boundary | Plausible attack | M0 control and limit |
|---|---|---|
| Text to envelope | Aliases or oversized input | Exact grammar, bounded input and canonical decode |
| Context to derivation | Ambiguous concatenation or context substitution | Length framing, fixed widths and explicit context |
| Registry bytes to records | Duplicate keys or conflicting bindings | Strict parsing, closed schema and semantic uniqueness |
| Version to selected data | Different bytes under the same version | Caller selects a trusted canonical digest |
| Historical data to current use | Expired or older snapshot selected | Explicit freshness and pairwise update checks |
| Static code to trust | Repeated code treated as a live identity proof | Separate decode, derivation and membership results |
| Source to paper | Stale evidence or changed source | Clean revision, input hashes and derivative inventory |

: Boundary crossings, adversary-controlled inputs, and corresponding M0 controls. {#tbl:security-boundaries}

Each row is a threat hypothesis paired with an implemented control. The separate repository threat model adds reachability evidence, residual assumptions, and severity calibration. Conformance tests inspect the behavior of individual controls.

The caller supplies a seed for derivation and keyed comparison. Thirty-two bytes define the input shape. Key generation must supply unpredictability independently, as distinguished from output width in [@rfc4086]. The CLI reads bounded seed files and reports fixed errors. Committed fixtures use public test keys. In-memory copies, interpreter temporaries, process snapshots, and host logs remain part of the caller's operational secret handling.

An attacker who can replace a registry and persuade a consumer to trust its new digest can choose the table the consumer uses. Hashing that table does not prevent the substitution. Likewise, an attacker who learns a valid static code can repeat it. The resulting risk is not addressed by a stronger checksum. Applications must not reuse a successful decode or membership result as an authorization capability unless they separately define and enforce that capability.

Reserved values and duplicate checks have narrow roles. They make special-value behavior explicit and prevent one accepted snapshot from containing ambiguous bindings. They do not protect every possible distributed issuance workflow. Multiple writers, stale snapshots, and race-free publication need coordination outside the single immutable snapshot object.

M0's pure lookup method minimizes ambient state, but purity does not imply privacy. A registry is an explicit mapping that its holder can inspect. Callsigns and UUIDv7 values may be identifying metadata. Future encrypted storage must address who can read the registry, which fields leak while locked, how backups are authenticated, and how seed rotation interacts with historical disclosure. Those questions are deferred, not answered by the local-only execution model.
