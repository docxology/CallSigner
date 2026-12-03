# The Harbor workflow from task lookup to citation verification `(HARBOR)` {#worked-example-and-typed-project-context}

Harbor Access Survey follows one reference from field inspection to editorial review. The same pair of files provides the inspection roster and the records used by the publication task. A separate editorial receipt binds two exact document revisions. The executable fixtures under `examples/project` let a reader check those stages independently. [@def:project-context; @eq:project-resolution; @def:editorial-citation]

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

![The Harbor project contains six named members. Directed links show task inputs, assignees, and the recorded document authors. The lower strip uses the decoded INSPECT value to find its UUID in the registry. The graph join uses that UUID to return the typed task and its links.](../output/figures/project-workflow.png){#fig:project-workflow width=95%}

## Typed links and closed project rosters `(EDGES/rd97)` {#type-the-edges-and-close-the-roster}

HARBOR contains PUBLISH, a Task that uses CHECKLIST and GUIDE and is assigned to REVIEW. CHECKLIST is a Document with an `authored-by` edge to FIELD. These four edge kinds follow [@tbl:project-relations]. Starting from PUBLISH, the full graph keeps both documents and both named teams in HARBOR's direct roster, illustrating [@prop:closed-project-roster]. The narrower Review handoff follows these same links to retain the required members under [@def:callsign-portfolio].

## Pinned lookup of project records `(RECORDS/t4rw)` {#resolve-the-project-and-its-individual-records}

A field coordinator can read the HARBOR proquints aloud, paste its z-base-32 code into a work note, or use the emoji surface in a local rendering experiment. Each selects the same project and six-member roster under the Full pair, as in [@prop:project-surface-invariance]. The literals below are the exact proquint and z-base-32 inputs. The checked `codes.json` file also retains the exact UTF-8 emoji envelope.

~~~text
cs1:harbor:7:v:mohaf-tujoj-tuguk-ditoj-fipur-rivah-vagup-zidoz:0z9kp3
cs1:harbor:7:b:trbp43qh6amskji5s6nqb6zwph:a55hh2
~~~

The following lookup starts with a copied document envelope. It uses the checked public pins and the fixture instant under [@def:bound-snapshot-pair]. The result includes callsign CHECKLIST, kind `document`, title `Field checklist`, and canonical ID `01a1e6cd-a800-7000-8000-000000000004`. The sole outgoing edge is `authored-by` to FIELD's ID `01a1e6cd-a800-7000-8000-000000000006`.

~~~sh
callsigner project resolve cs1:harbor:7:b:u4nf9y4cfrmf83fmc6xwgekwjw:aums5e \
  --registry examples/project/registry.json \
  --sha256 7c9652fef694837b202245fd4af084580d243ed708bd104ecc0ed437f764578b \
  --graph examples/project/graph.json \
  --graph-sha256 3e9577aa550a7f2bd3651f183c59b5baf30d8c1d78e1acc8b2722341c49a2756 \
  --at 2026-11-17T12:00:00Z
~~~

## Resolve source identity and cite a passage `(CITING/5ae9)` {#resolve-a-cited-source-in-an-editorial-workflow}

The Review editor prepares GUIDE for readers who will consult it for access procedures. GUIDE section 2 quotes an instruction from CHECKLIST section 1 and links to that section. The graph identifies the two documents and records that PUBLISH uses both. The editor supplies the citation occurrence, including the location in each document and the reason for the citation.

For this exercise, the editor expects both documents to appear as PUBLISH dependencies. Take $p$ to be HARBOR's UUID, $q$ to be PUBLISH's UUID, and $d,u$ to be the GUIDE and CHECKLIST UUIDs. The walkthrough resolves the records and tests $q\in C_G(p)$ and $\{d,u\}\subseteq U_G(q)$ using [@eq:project-members] and [@eq:task-document-dependencies]. [@tbl:harbor-citation-occurrence] records the editor's choices for this occurrence.

| Field | Value for the example | Authority for the value |
|---|---|---|
| Citing record | GUIDE, UUID ending 000005 | Resolved Harbor document |
| Citing anchor | Section 2 of Access guide | Editor's draft |
| Cited record | CHECKLIST, UUID ending 000004 | Resolved Harbor document |
| Source locator | Section 1 of Field checklist | Editor's citation record |
| Purpose | Source for the procedure | Editor's citation record |
| Related actor | FIELD, UUID ending 000006 | CHECKLIST's `authored-by` edge |

: Editorial citation built from two admitted document identities and synthetic, application-owned location and purpose fields. The repository walkthrough resolves the documents and checks PUBLISH's dependencies. The application supplies the citation record. {#tbl:harbor-citation-occurrence}

The source projected by [@eq:citation-source-projection] is the CHECKLIST UUID resolved above. Other Harbor occurrences that cite CHECKLIST can reuse its z-base-32 envelope and carry their own section locators.

## Verify exact revisions and quoted text `(QUOTES/exts)` {#verify-the-cited-revision}

The editorial exercise supplies two UTF-8 documents and a citation evidence file. The registry and graph pins identify the selected task and document records. The document digests identify the exact revisions used to check the occurrence. The replay resolves PUBLISH's inputs, verifies both document files, and checks the link and quotation at their recorded locators. [@fig:citation-audit] follows those checks for a single occurrence.

> Record the tide stage before inspecting the landing.

![The pinned Harbor graph links PUBLISH to GUIDE and CHECKLIST. The citation audit compares the complete SHA-256 digests of both document files and checks that GUIDE section 2 links to CHECKLIST section 1 and repeats its quoted sentence. The diagram shows digest prefixes from the checked sidecar.](../output/figures/citation-audit.png){#fig:citation-audit width=96%}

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
