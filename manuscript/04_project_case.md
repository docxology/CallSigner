# Worked example and typed project context

## Link records through the registry

The Harbor Access Survey is a synthetic project with two tasks, two documents, and two groups. It illustrates how a team can share a selection code in several channels and recover one record with its project context. In [@tbl:project-catalog], callsigns identify rows in the discussion and display names explain their roles. All seven exact UUIDs and all 21 envelopes appear in the checked fixture. The UUID suffix column abbreviates the last six digits for print only.

| Kind | Callsign | Display title | UUID suffix |
|---|---|---|---|
| Project | HARBOR | Harbor Access Survey | 000001 |
| Task | INSPECT | Inspect the landing | 000002 |
| Task | PUBLISH | Publish the access guide | 000003 |
| Document | CHECKLIST | Field checklist | 000004 |
| Document | GUIDE | Access guide | 000005 |
| Entity | FIELD | Field team | 000006 |
| Entity | REVIEW | Review desk | 000007 |

: Seven records in namespace harbor and epoch 7. Callsigns and short UUID suffixes are display aids. The registry and graph join on the full canonical UUID. {#tbl:project-catalog}

The registry maps a 128-bit value and its context to a UUID. The separate project sidecar maps that UUID to a kind, a display title, and directed typed edges. This resembles the source, relation, and target model in Web Linking [@rfc8288], with local UUIDs and a closed vocabulary. The work-plan relations can be compared with the attribution and responsibility relations in PROV-DM [@prov2013]. The local kind Entity represents a team or desk here. The fixture records no executed activity, actor authentication, or historical provenance.

::: {.definition #def:project-context title="Project membership and in-scope edges"}
Let $G(u)$ denote the typed record keyed by UUID $u$ in graph $G$, and let $E_G$ be its set of directed relation triples. A project $p$ has a set of direct members given by its outgoing containment edges.

$$
C_G(p)=\{u:(p,\mathrm{contains},u)\in E_G\}.
$$ {#eq:project-members}

Each non-project record belongs to at least one such set. For every non-containment edge from $u$ to $w$, every project containing $u$ must also contain $w$. An admitted edge also obeys the source and target kinds in [@tbl:project-relations].
:::

| Relation | Admitted source | Admitted target |
|---|---|---|
| contains | Project | Task, Document, or Entity |
| uses | Task | Document |
| assigned-to | Task | Entity |
| authored-by | Document | Entity |

: Edge types in the local sidecar. The target must be a node in the graph, and each record's UUID must appear in the selected registry. {#tbl:project-relations}

The diagram in [@fig:project-workflow] places the records of [@eq:project-members] in a project frame. INSPECT uses the CHECKLIST and is assigned to FIELD. PUBLISH uses both CHECKLIST and GUIDE and is assigned to REVIEW. CHECKLIST credits FIELD, and GUIDE credits REVIEW. The shared checklist gives both tasks one reference rather than duplicating the document's identity. These are assertions in the selected graph. The graph carries no document bytes and does not grant access to documents.

![Harbor Access Survey project graph. The project contains the six records inside the frame. Both tasks use the field checklist. Each task points to its assignee, and each document points to its author. The lower strip shows how an envelope reaches a typed record through the registry UUID.](../output/figures/project-workflow.png){#fig:project-workflow width=95%}

## Resolve from any of the three surfaces

For the read in [@eq:project-resolution], choose snapshot $S$ and graph $G$ by their separate canonical SHA-256 digests. Check the graph's registry digest against $S$ and evaluate the registry at a selected time $t$. Let $\operatorname{id}$ extract the full UUID from a registry binding and let $\operatorname{expand}_{S}$ perform the exact lookup in [@def:scoped-lookup].

$$
\operatorname{resolve}_{S,G,t}(c)
  = G\!\left(\operatorname{id}(\operatorname{expand}_{S}(c))\right).
$$ {#eq:project-resolution}

The CLI fails if the pins, time, envelope, or graph membership checks fail. For a project record it returns the roster of direct members as well. Each returned member contains its declared outgoing edges, and the containment rule in [@def:project-context] keeps those edge targets in the same roster.

::: {.proposition #prop:project-surface-invariance title="Surface-invariant project resolution"}
For a fixed admitted $S$, $G$, and $t$, any two valid envelopes with the same namespace, epoch, and raw value select the same record in [@eq:project-resolution]. If that record is a project, they select the same typed member roster.
:::

By [@prop:surface-round-trip], the surface decoders recover the same raw value. Both inputs then use the same registry key and yield the same UUID. The graph has one record per UUID, and its containment edges select the same members under either input. The local result in [@prop:project-surface-invariance] depends on the pinned data and carries no claim about who supplied the static envelope.

In the fixture, a field coordinator can read the HARBOR proquints aloud, paste its z-base-32 code into a work note, or use the emoji surface for a local rendering experiment. The next two literals are the exact proquint and z-base-32 HARBOR inputs. The JSON fixture retains the emoji string as its exact UTF-8 sequence.

~~~text
cs1:harbor:7:v:mohaf-tujoj-tuguk-ditoj-fipur-rivah-vagup-zidoz:0z9kp3
cs1:harbor:7:b:trbp43qh6amskji5s6nqb6zwph:a55hh2
~~~

Run the installed CLI with either input and the example pins from the fixture instructions. For the historical demonstration, set the clock argument to the stored instant in the codes.json fixture. This yields HARBOR plus six typed members. Resolving the PUBLISH envelope directly instead yields a task with three outgoing edges, which name two documents and its assigned review desk. These checks use the registry and graph without needing the seed.

## Reproduce the example and challenge the binding

The fixture generator derives all seven values using the public 32-byte sequence with integers 0 through 31. It computes the three surfaces separately with the independent vector oracle and emits both selected digest pins. Check the three committed JSON files from the source checkout.

~~~sh
python scripts/generate_project_example.py --check
~~~

The source archive includes the registry, graph, full envelopes, and executable usage instructions under examples/project. [@tbl:project-checks] gives four reproducible checks and explains which input binding they exercise. The CLI's graph records describe work. A title change does not reassign the UUID or change its code value.

| Trial | Expected result |
|---|---|
| Resolve HARBOR on all three surfaces at the fixture instant | One project and the same six-member roster |
| Resolve PUBLISH at the same instant | One task with two uses edges and one assigned-to edge |
| Alter a graph title while retaining the original graph pin | Graph digest mismatch |
| Evaluate the unchanged pair at the exact registry expiry | Registry freshness failure |

: Deterministic checks for the two-file project workflow. The time check uses the registry's half-open validity interval. {#tbl:project-checks}

An operator can choose a new graph pin when the work plan changes under the same registry. A new registry snapshot requires a graph bound to that snapshot's digest and a fresh explicit selection of the pair. The sidecar adds application context to CallSigner's lookup contract while keeping project metadata outside the identifier.
