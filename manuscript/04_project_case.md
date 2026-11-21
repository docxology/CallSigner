# The Harbor workflow from task lookup to citation verification `(HARBOR)` {#worked-example-and-typed-project-context}

## The Harbor roster and its dependencies `(ROSTER/ewe6)` {#read-the-harbor-handoff}

The Harbor Access Survey is a fictional project with one inspection job and one publication job. The Field team carries out INSPECT at the landing and works from CHECKLIST, a document it authored. The Review desk carries out PUBLISH using both that checklist and GUIDE, the Access guide it authored. CHECKLIST supplies the field procedure. GUIDE communicates it to readers and cites the checklist so they can locate its source.

`HARBOR` is the callsign for the project record. Under the Full selection its envelope resolves to that record and all six members. An INSPECT envelope selects the task and its links to CHECKLIST and FIELD. A CHECKLIST envelope selects a document record, and a FIELD envelope selects the team entity. These four envelopes all carry namespace `harbor` and epoch `7`, written `harbor/7` here. Field and Review describe smaller handoffs of records in that same scope [@def:callsign-portfolio]. Read the full roster in [@tbl:project-catalog] or follow the directed links in [@fig:project-workflow].

| Graph kind | Callsign | Display title | UUID suffix | Selected relation targets |
|---|---|---|---|---|
| Project | HARBOR | Harbor Access Survey | 000001 | Contains all six records below |
| Task | INSPECT | Inspect the landing | 000002 | Uses CHECKLIST, assigned to FIELD |
| Task | PUBLISH | Publish the access guide | 000003 | Uses CHECKLIST and GUIDE, assigned to REVIEW |
| Document | CHECKLIST | Field checklist | 000004 | Authored by FIELD |
| Document | GUIDE | Access guide | 000005 | Authored by REVIEW |
| Entity | FIELD | Field team | 000006 | No outgoing relations |
| Entity | REVIEW | Review desk | 000007 | No outgoing relations |

: Complete roster and outgoing links for the pinned Harbor registry and graph in namespace harbor and epoch 7. The suffixes abbreviate the full UUIDs for print. Records join on the canonical UUID, and the callsigns and titles provide display context. {#tbl:project-catalog}

The registry maps a scoped 128-bit value to a UUID. The graph then maps the UUID to a kind, title, and directed relations. The graph's triples follow the source, relation, and target structure of Web Linking [@rfc8288]. The role of `authored-by` resembles attribution in PROV-DM [@prov2013]. The local Entity kind denotes named organizational actors in this fixture. Each edge is a claim in the selected graph.

![Harbor's seven-record handoff. The project contains both tasks, both documents, and both named entities. Follow PUBLISH to its document dependencies and the Review desk, then follow CHECKLIST to the Field team. The lower strip shows the registry-to-graph join used to recover any of those typed records.](../output/figures/project-workflow.png){#fig:project-workflow width=95%}

## Typed links and closed project rosters `(EDGES/rd97)` {#type-the-edges-and-close-the-roster}

::: {.definition #def:project-context title="Project membership and in-scope edges"}
Let $G(u)$ denote the typed record keyed by UUID $u$ in graph $G$, and let $E_G$ be its set of directed relation triples. A project $p$ has a set of direct members given by its outgoing containment edges.

$$
C_G(p)=\{u:(p,\mathrm{contains},u)\in E_G\}.
$$ {#eq:project-members}

Let $P_G(u)=\{p:u\in C_G(p)\}$ be the projects that contain $u$. Every non-project record satisfies $P_G(u)\ne\varnothing$. For every admitted non-containment edge $(u,r,w)$,

$$
P_G(u)\subseteq P_G(w).
$$ {#eq:project-edge-scope}

Each edge also obeys the endpoint kinds in [@tbl:project-relations].
:::

| Relation | Admitted source | Admitted target | Harbor edge |
|---|---|---|---|
| `contains` | Project | Task, Document, or Entity | HARBOR → PUBLISH |
| `uses` | Task | Document | PUBLISH → CHECKLIST |
| `assigned-to` | Task | Entity | PUBLISH → REVIEW |
| `authored-by` | Document | Entity | CHECKLIST → FIELD |

: The four admitted relations and one concrete edge per kind. The graph requires each target to be present, and the selected registry must enroll every graph UUID. {#tbl:project-relations}

::: {.proposition #prop:closed-project-roster title="Closure of a project's direct roster"}
If $u\in C_G(p)$ and $u$ has an outgoing relation to $w$, then $w\in C_G(p)$.
:::

**Argument.** A member of a direct roster is a task, document, or entity, so its outgoing edges are non-containment edges by [@tbl:project-relations]. Apply [@eq:project-edge-scope] to $p\in P_G(u)$ to conclude $p\in P_G(w)$. For Harbor this closes the chain from PUBLISH to CHECKLIST and its recorded author FIELD inside one roster. The rule also covers shared documents and entities across projects.

## Pinned lookup of project records `(RECORDS/t4rw)` {#resolve-the-project-and-its-individual-records}

For [@eq:project-resolution], choose registry $S$ and graph $G$ by their separate canonical SHA-256 digests. Validate their binding and select the instant $t$ for registry freshness. Let $\operatorname{id}$ extract the UUID from a registry binding and $\operatorname{expand}_{S}$ perform the exact lookup in [@def:scoped-lookup].

$$
\operatorname{resolve}_{S,G,t}(c)
  = G\!\left(\operatorname{id}(\operatorname{expand}_{S}(c))\right).
$$ {#eq:project-resolution}

::: {.definition #def:bound-snapshot-pair title="Admission of a selected registry and graph"}
Write $h_S,h_G$ for the caller-selected digests and $H_S,H_G$ for the digests calculated over the admitted canonical data. Let $\operatorname{registry}(G)$ denote the stored registry digest in the graph. The CLI requires

$$
H_S=h_S,\quad H_G=h_G,\quad
\operatorname{registry}(G)=H_S,\quad
\operatorname{Fresh}(S,t).
$$ {#eq:bound-snapshot-admission}

Graph validation also requires unique UUID keys enrolled in $S$ and the endpoint and membership rules in [@def:project-context].
:::

The composition is defined only when both lookups succeed. An undefined lookup produces an error in `project resolve`. A successful project lookup returns the project and its direct member records, with their outgoing edges. A successful task, document, or entity lookup returns the selected record and its own outgoing edges. A task's target UUIDs can be joined to the member records previously returned for its project.

::: {.proposition #prop:project-surface-invariance title="Surface-invariant project resolution"}
For fixed admitted $S$, $G$, and $t$, two valid envelopes with the same namespace, epoch, and raw value both fail resolution or select the same typed record. For a project record, they also select the same typed member roster.
:::

By [@prop:surface-round-trip], both decoders recover the same raw value. The scoped registry key is the same, so the lookups have the same outcome. If both lookups succeed, the unique graph record and its containment edges determine the result.

In the fixture, a field coordinator can read the HARBOR proquints aloud, paste its z-base-32 code into a work note, or use the emoji surface in a local rendering experiment. The literals below are the exact proquint and z-base-32 HARBOR inputs. The checked `codes.json` file also retains the exact UTF-8 emoji envelope.

~~~text
cs1:harbor:7:v:mohaf-tujoj-tuguk-ditoj-fipur-rivah-vagup-zidoz:0z9kp3
cs1:harbor:7:b:trbp43qh6amskji5s6nqb6zwph:a55hh2
~~~

The following lookup starts with a copied document envelope. It uses the checked public pins and the fixture instant. The result includes callsign CHECKLIST, kind `document`, title `Field checklist`, and canonical ID `01a1e6cd-a800-7000-8000-000000000004`. The sole outgoing edge is `authored-by` to FIELD's ID `01a1e6cd-a800-7000-8000-000000000006`.

~~~sh
callsigner project resolve cs1:harbor:7:b:u4nf9y4cfrmf83fmc6xwgekwjw:aums5e \
  --registry examples/project/registry.json \
  --sha256 7c9652fef694837b202245fd4af084580d243ed708bd104ecc0ed437f764578b \
  --graph examples/project/graph.json \
  --graph-sha256 3e9577aa550a7f2bd3651f183c59b5baf30d8c1d78e1acc8b2722341c49a2756 \
  --at 2026-11-17T12:00:00Z
~~~

## Resolve source identity and cite a passage `(CITING/5ae9)` {#resolve-a-cited-source-in-an-editorial-workflow}

The fictional Review editor prepares GUIDE for readers who will consult it for access procedures. Section 2 of GUIDE quotes a concrete instruction from CHECKLIST section 1. The procedure tells Field to record the tide stage before inspecting the landing. The quotation and citation let a reader trace that instruction to its source. The graph identifies the two documents and records that PUBLISH uses both. The editor supplies the citation occurrence, including the location in each document and the reason for the citation. CiTO likewise distinguishes the reference made in a citing work from its bibliographic resource and provides a vocabulary for reasons to cite a source [@shotton2010cito].

::: {.definition #def:editorial-citation title="Document identity and citation occurrence"}
For an application that tracks references, let $O=(d,a,u,\ell,r)$ record a citing document UUID $d$, local citing anchor $a$, cited document UUID $u$, cited locator $\ell$, and purpose $r$. The source projection sends the occurrence to its target identity.

$$
\pi_{\mathrm{source}}(d,a,u,\ell,r)=u.
$$ {#eq:citation-source-projection}

An application can bind each locator to a document revision when it requires edition-specific references.
:::

For this exercise the editor expects both documents to appear as PUBLISH dependencies. Given project $p=\mathrm{HARBOR}$ and task $q=\mathrm{PUBLISH}$, set

$$
U_G(q)=\{u:(q,\mathrm{uses},u)\in E_G\}.
$$ {#eq:task-document-dependencies}

The walkthrough checks $q\in C_G(p)$ and $\{d,u\}\subseteq U_G(q)$ after resolving the CHECKLIST envelope. By [@tbl:project-relations] and [@prop:closed-project-roster], the resolved IDs are document records within the project. Those are the application prerequisites for the draft reference, whose editor-owned fields are shown in [@tbl:harbor-citation-occurrence].

| Field | Value for the example | Authority for the value |
|---|---|---|
| Citing record | GUIDE, UUID ending 000005 | Resolved Harbor document |
| Citing anchor | Section 2 of Access guide | Editor's draft |
| Cited record | CHECKLIST, UUID ending 000004 | Resolved Harbor document |
| Source locator | Section 1 of Field checklist | Editor's citation record |
| Purpose | Source for the procedure | Editor's citation record |
| Related actor | FIELD, UUID ending 000006 | CHECKLIST's `authored-by` edge |

: Editorial citation built from two admitted document identities and synthetic, application-owned location and purpose fields. The repository walkthrough resolves the documents and checks PUBLISH's dependencies. The application supplies the citation record. {#tbl:harbor-citation-occurrence}

Applying [@eq:citation-source-projection] to separate instances of [@def:editorial-citation] can yield the same target UUID. Those instances can reuse the same Base32 CHECKLIST envelope in this scope. To verify a quotation or identify an exact edition, the editorial system must also obtain the source bytes and verify the relevant revision or digest. The registry and graph pins establish which identity and relation assertions the reader selected. A production bibliography can associate a DOI or other persistent identifier with a local document UUID while keeping citation occurrences in the writing system.

## Verify exact revisions and quoted text `(QUOTES/exts)` {#verify-the-cited-revision}

The editorial exercise ships two small UTF-8 documents and an application-side citation evidence sidecar. It pins the registry and graph separately from the document bytes. First resolve the graph records and PUBLISH's inputs. Then match the source bytes, locate the stipulated sections, and compare the quoted sentence under the cited section with the quoting paragraph. [@fig:citation-audit] shows the three checks on the same worked occurrence.

![The Harbor citation audit first selects the registry and graph and checks that PUBLISH uses GUIDE and CHECKLIST. It then compares the complete SHA-256 digests of the two exact document files. Finally it checks that GUIDE section 2 quotes a sentence from CHECKLIST section 1. Each outcome is evidence of its own stated input and scope.](../output/figures/citation-audit.png){#fig:citation-audit width=96%}

The checker reports successful fixture replay. Independently selected pins and application authority determine what that observation supports in deployment. In this example, the citation is stored with the exact locators, purpose, and quotation. The graph records authorship and task inputs as separate relations.

~~~sh
python examples/project/citation_evidence.py --check
~~~

## Harbor replay and expected results `(CASEQA/ha87)` {#reproduce-the-example}

The independent vector oracle derives all seven fixture values using a public 32-byte sequence with integers 0 through 31, then emits their three surfaces and the digest pair. Check the committed fixtures from a source checkout.

~~~sh
python scripts/generate_project_example.py --check
~~~

The source archive includes executable walkthrough instructions under `examples/project`. The walkthrough validates the pins and all 13 graph edges, resolves all seven records by exact published envelopes, compares HARBOR across all three surfaces, and checks the editor's application rule for the citation. The seed is needed to regenerate the original codes. The recipient's resolution uses public envelopes with the selected registry and graph.

| Trial | Expected result |
|---|---|
| Resolve HARBOR on `v`, `b`, and `e` | Same project and six-member roster each time |
| Resolve PUBLISH on `b` | Two document uses and one assignment to REVIEW |
| Resolve CHECKLIST on `b` | One document record with an authorship claim pointing to FIELD |
| Resolve FIELD on `b` | One entity record with an empty outgoing relation list |
| Verify the published GUIDE to CHECKLIST evidence | Pinned graph uses, two exact document revisions, and a matching quote at the selected locations |
| Alter a graph title and keep its original pin | Graph digest check fails |
| Evaluate the unchanged pair at registry expiry | Registry freshness check fails |

: Expected observations for the project and citation exercise. The first five use the public fixture instant. The time check exercises the exclusive upper bound of the registry's validity interval. {#tbl:project-checks}

An operator can choose a new graph pin when the work plan changes under the same registry. A new registry snapshot requires a graph bound to its digest and explicit selection of the pair. The issuance tuple in [@def:issuance-input] determines the code. [@def:callsign-portfolio] constructs smaller handoffs from this fixture while retaining the dependencies of each selected member.
