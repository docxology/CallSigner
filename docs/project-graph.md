# Project graphs

Start with the fictional Harbor Access Survey. It contains an inspection task and a publication task. Both use the Field checklist. Publication also uses the Access guide. The Field team is assigned the inspection and is the checklist's recorded author. The Review desk is assigned publication and is the guide's recorded author. Each team is an Entity record. The guide's citation to the checklist has separate editorial evidence. [Harbor project and citation](../examples/project/README.md)

A project graph adds kinds, titles, and named links to identities in a validated CallSigner registry. The registry holds identities, callsigns, code values, and tags. The graph is a separate JSON document keyed by those UUIDs. It may cover a subset of the registry. In Harbor, the project callsign is `HARBOR`, and all seven records use codes in namespace `harbor` and epoch `7`.

The [Harbor walkthrough](../examples/project/README.md#follow-the-project-and-a-citation) resolves the project and each record. The [portfolio replay](../examples/portfolios/README.md) narrows the same project to task-specific Field and Review views while retaining the dependencies needed to interpret each task. The [structured export](portfolio-export.md) compares views side by side and records both the structured results and their PNG digest.

## Record and edge contract

The four top-level fields are `format` with value `callsigner-project-graph`, `schema_version` with value `1.0.0`, `registry_sha256`, and `records`. The registry pin is the canonical SHA-256 of the validated registry. Each record has exactly `canonical_id`, `kind`, `title`, and `relations`. Each relation has exactly `relation` and `target`.

| Relation | Source | Target |
| --- | --- | --- |
| `contains` | Project | Task, document, or entity |
| `uses` | Task | Document |
| `assigned-to` | Task | Entity |
| `authored-by` | Document | Entity |

Kinds and relation names are lowercase. Record and target IDs use the canonical UUIDv7 grammar from the registry. IDs are unique in one graph, and each record ID must occur in the selected registry. Every target must occur in the graph with the required kind. Each nonproject record belongs to at least one project. Every dependency from a record must remain visible in each project that contains the source. This makes each project's member view closed under those links, including when projects share a document or entity.

The graph admits 1 to 10,000 records, up to 256 outbound edges per record, and 2 MiB of raw and canonical JSON independently. JSON input must be UTF-8 and admission rejects a byte-order mark, duplicate object keys, and number literals anywhere in the document. Schema validation and semantic checks cover registry membership, duplicate records and relations, relation endpoints, project closure, and digest binding. [Graph schema](../src/callsigner/schemas/project-graph-v1.schema.json)

Titles are printable display strings of 1 to 160 Unicode code points with no surrounding whitespace. Printability follows `str.isprintable()` and the Unicode data of the Python interpreter performing admission. A title using a newly assigned character can be accepted by a newer interpreter and rejected by an older one. Validate against every target runtime before distributing a snapshot, or use printable ASCII titles for the most portable admission. When a graph is admitted, its canonical bytes preserve the exact title and its digest is independent of the runtime's Unicode version. Optional labels belong in titles, and identity comparisons use UUIDs.

## Select and resolve

The [command reference](cli.md) and [Python API](python-api.md) describe the interfaces and failure modes.

| Command | Result |
| --- | --- |
| `callsigner project schema` | Bundled graph JSON Schema |
| `callsigner project canonicalize FILE` | Canonical graph bytes for packaging and digest calculation |
| `callsigner project validate` | Validated graph and registry pins, context, freshness and counts |
| `callsigner project resolve CODE` | Record and typed relations, plus member records for a project |

For offline packaging, run `callsigner project canonicalize FILE --registry FILE --sha256 PIN` and hash the exact output bytes with SHA-256. The command validates the graph's internal registry binding and accepts `--graph-sha256 PIN` to verify an existing graph digest. Canonicalization is independent of the registry's validity interval. Editing a title or relation requires a new graph digest.

Both `project validate` and `project resolve` require `--registry`, `--sha256`, `--graph`, and `--graph-sha256`. Acquire both expected digests from a source trusted for the selection. The fixture uses published example pins. Matching a pin establishes content equality, and the graph's internal registry pin binds the graph to that registry snapshot. Both commands check registry freshness at the current UTC time by default. Supply the same snapshots, pins, and fixed `--at` time to reproduce a lookup.

In Python, construct a validated immutable graph with `ProjectGraph.from_json(payload, registry=registry, expected_sha256=graph_digest)`. When assembling a graph in memory, pass the same fields and records as a mapping to `ProjectGraph.from_dict(mapping, registry=registry, expected_sha256=graph_digest)`. Use `resolve(code)` for the registry-to-graph join, `record(canonical_id)` for direct lookup, and `members(project_id)` for the project view. These methods are deterministic and do not read the clock. Call `registry.check_freshness(at)` where the application decides which as-of time it trusts.

Canonical graph bytes sort object keys and records by canonical ID, and sort each relation list by relation and target. Compact UTF-8 JSON has no trailing newline. Canonicalization preserves titles. Registry callsigns may be shown in results and are read from the selected registry.

A graph stays bound to one canonical registry digest. If a new registry changes that digest, build and validate a graph with the new `registry_sha256` before issuing the updated pair. Even an append-only registry addition changes the binding. Recheck graph membership and closure, then obtain and distribute the new graph digest alongside the new registry digest. [Registry update policy](registry-format.md#snapshot-comparison-and-updates)

Treat edges as claims authored in the graph. They identify a document record or an entity reference. They do not fetch or hash the document body, attest authorship, grant access, expose a task tracker, or authenticate a speaker.

## Represent a cited document

Enroll the source work or chosen edition as a Document record. Associate bibliographic fields such as DOI, edition, publication venue, or artifact digest with its UUID in the application's bibliography or document store. The graph's four record kinds and edge vocabulary still apply. The composing editor separately records each citation occurrence with a citing document revision and anchor, the source UUID, and any edition-specific locator or purpose. Many occurrences can refer to one source UUID and use the same selection envelope.

A task's `uses` edge identifies a document dependency. Resolve the publication task, citing document, and cited document under the same selected pair before checking that both documents are in the task's dependency set. That is the editorial policy demonstrated by the [Harbor citation walkthrough](../examples/project/README.md#follow-the-project-and-a-citation). Claims about the cited passage depend on the application's document revision and locator, while the graph and registry pins bind the resolved record and relation data.
