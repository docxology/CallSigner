# Trust, integrity, and operating assumptions

CallSigner checks local inputs at the boundaries in [@tbl:security-boundaries]. Its trusted computing base comprises the interpreter, installed dependencies, and operating system. A caller controls seed handling, selection of digest pins, and interpretation of successful lookups. The separation of local evidence and application authority follows the security principles of [@saltzer1975] and the end-to-end placement argument of [@saltzer1984].

| Boundary | Input subject to change | Scoped control |
|---|---|---|
| Text to envelope | Spelling, length, context, checksum | Exact grammar, bounded parsing, canonical re-encoding |
| Input to keyed derivation | Namespace, epoch, UUID | Injective framing and scoped verification |
| Data to records | Registry and graph bytes | Strict parser, closed schema, unique keys, and checked edges |
| Pin to selected data | Digest and candidate snapshot | Selection through the caller's trusted channel |
| Time to admitted use | Evaluation time and timestamps | Validity interval and pairwise update checks |
| Resolution to application action | Code and requested operation | Scope and membership evidence for application policy |
| Source to manuscript | Build inputs and supplied report | Source hashes, tool identity, and derivative inventory |

: Assurance boundaries. Each control supports a bounded decision with an explicit input. The caller supplies selection authority and application policy. {#tbl:security-boundaries}

## Keys and digest pins

The 32-byte seed has a specified width. Its unpredictability depends on the generation procedure [@rfc4086]. Committed fixtures use public test seeds. Deployment protects seed files and process memory using its own operating controls. The code and public digest may be appropriate to share even when enrolled metadata is sensitive. A consumer with the registry can inspect the assigned callsigns and UUIDs, including UUIDv7 time fields.

::: {.definition #def:pin-authority title="Content evidence under a trusted pin"}
For admitted canonical bytes $b$ and caller-selected digest $h$, the pin check establishes the equality $\operatorname{SHA256}(b)=h$. Using this equality to select an intended record set requires a trusted association between $h$ and that set.
:::

Collision resistance and second-preimage resistance concern different experiments [@rogaway2004]. The fixed-reference interpretation of [@def:pin-authority] assumes a trusted intended input and pin. The caller that lets an unauthenticated source choose its own pin has only a consistency check for that candidate. Two pins are required in the project CLI because each file supplies different data. The graph's stored registry digest checks their consistency under [@def:bound-snapshot-pair].

## Application interpretation

A static accepted envelope can be repeated. [@tbl:design-choices] separates the resulting interpretation from decisions about a live party, authorization, or document custody. An application uses a fresh exchange with transcript and counterparty evidence when identity proof requires liveness. A user interface can display a successful resolution as a matched local record and display authorization separately if its own policy establishes that outcome.

The per-snapshot uniqueness controls protect a local read. Distributed enrollment also depends on coordination of writers and selection of a trusted baseline before publishing a candidate. Registry freshness uses the caller's supplied time, and reproducibility under a selected graph uses both pins.
