# Compact codes for work handoffs and selected lookup `(SCOPE)` {#scope-and-contribution}

People relay work references in messages, speech, printed checklists, and files passed between systems. A short title can recur across projects, and the recipient may hold only a subset of the records the sender has. CallSigner gives an application a compact reference it can carry through those handoffs and resolve offline against data that the recipient has selected. A work coordinator can send one task envelope and let the recipient recover the relevant checklist and team from an admitted project view.

The issuer supplies a 32-byte secret seed, a namespace and epoch, and the UUIDv7 of the identity. The codec derives a scoped 128-bit value and represents it as proquints, z-base-32, or a fixed emoji alphabet. Each surface is a reversible rendering of the same value. A reader can decode the envelope to recover its context and value. With a selected registry, an expected digest, and an evaluation time, the reader can look up the canonical UUID. With an admitted project graph, the reader can also recover a typed record and its declared relationships. [@fig:graphical-abstract] illustrates these steps. A seed holder can separately recompute the derivation for the exact issuance inputs.

The selected data determines how much context the recipient can recover. A registry can bind an identity on its own. A project graph can add relations among projects, tasks, documents, and named entities. [@def:callsign-portfolio] retains the dependencies of selected work records to give a recipient a smaller project view. A portfolio export tests the same envelopes across several selected views and returns ordered outcomes in canonical JSON with a reproducible PNG summary [@fig:graphical-verification]. Editorial evidence can connect document identities to exact revisions, section locators, and a quotation.

::: {.definition #def:resolution-request title="Selected resolution inputs"}
A resolution request contains an envelope $c$ and a selected registry $S$. A graph request also carries the selected graph $G$. A CLI request supplies a digest for each selected file and evaluates freshness at an explicit or runtime-selected instant $t$. The request's application context determines how the caller obtains those pins and what action a successful result permits.
:::

The method composes four contracts. Injective framing gives each allowed context and UUID one byte message. Canonical surfaces give each scope, surface, and value one admitted envelope. A selected registry supplies at most one binding for a scoped value. The graph supplies at most one typed record per UUID and checks the kinds and project membership of relationship endpoints. [@def:resolution-request] makes data selection a caller input. The provenance of a trusted pin determines which file comparison the caller can rely on [@def:pin-authority]. Publisher identity, a live speaker's identity, exact document bytes, and application permissions each require evidence for that claim [@tbl:security-boundaries].

Try the package on this paper. Copy the full LEAK envelope from the cover or from the heading index. It addresses the subsection on disclosure within INFO. First resolve the typed document under the full pinned pair. Then replay the same envelope across Full, Main graph, and Main paired. The second command returns a document, a registry binding only, and an in-scope miss, in that order. The HTML edition labels that subsection LEAK 08.04, followed by the first two symbols of its emoji payload. The catalog number gives the authored position, including the opening plates. Two symbols from an alphabet of size 16 can show only $16^2 = 256$ previews. ABSTRACT and CITING share a preview in this edition. The complete 32-symbol emoji payload carries the full 128-bit value. The linked index gives all three exact envelopes and an offline replay.

~~~sh
python examples/heading-index/replay.py resolve \
  cs1:manuscript:1:b:whytob9idbxp7fewzh57hohmay:zchqv7
python examples/heading-index/reading_demo.py compare \
  cs1:manuscript:1:b:whytob9idbxp7fewzh57hohmay:zchqv7
~~~

The fictional Harbor Access Survey demonstrates inspection and publication handoffs. The Field team inspects a landing using the Field checklist. The Review desk prepares an Access guide, which quotes the checklist's procedure. [@fig:graphical-case] relates the work records and [@tbl:harbor-citation-occurrence] traces the quoted passage to its source. The callsign `HARBOR` names the project record. The shorthand `harbor/7` identifies namespace `harbor` and epoch `7`, the scope shared by all seven records in [@tbl:project-catalog].

The Full, Field, and Review views select different files within `harbor/7`. For example, the same INSPECT envelope returns a task in the Full view, a registry binding in the Review graph-only package, and an in-scope registry miss in the Review paired package [@def:scoped-lookup]. The supplements reproduce these differences and compare them with a second fictional inventory, Equipment Yard. Yard has its own scope and a distinct task also named INSPECT. Together the examples show how record availability within a scope differs from crossing into another scope.

The evaluation couples executable conformance cases with a separately pinned manuscript build. The protocol and schema documentation specify the normative byte and data contracts. The Python API and command line use the same validation rules.
