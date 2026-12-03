# Compact codes for work handoffs and selected lookup `(SCOPE)` {#scope-and-contribution}

A document reference can pass from a catalogue to an editorial note and then to an offline review package. Each recipient may hold different files from the same namespace and epoch. One can recover the document and its recorded relationships. Another can recover only its identity. A third encounters a missing registry binding. The question is how to keep the text reference stable while stating exactly what each set of files establishes.

CallSigner uses a UUIDv7 for record identity and a SHA-256 digest for snapshot identity. An envelope carries a scoped value derived from the UUID. The selected registry binds that value back to the UUID, and a project graph adds typed relations keyed by the UUID. These roles draw on different standards for identifiers, hash names, and canonical representation. The snapshot format uses the project-specific normalization in [@def:canonical-snapshot]. [@rfc9562; @rfc6920; @rfc8785]

For editorial use, the graph expresses record-level relations. A citation occurrence adds which revision cites which source, where the relevant passage appears, and why it was cited. Web Linking provides the source–relation–target structure, PROV-DM models attribution, and CiTO supplies a vocabulary for citation purpose. The Harbor case shows how the application's occurrence record connects these ideas to the exact document bytes. [@rfc8288; @prov2013; @shotton2010cito]

### Reference, lookup, and authority {#scope-reference-model .unnumbered .unlisted}

The inputs in [@def:issuance-input] are a 32-byte seed, namespace, epoch, and UUIDv7. Proquints, z-base-32, and Emoji16 provide three reversible renderings of the derived value. Decoding checks canonical form and the public checksum and yields the scope and value. A seed holder can check the static derivation against the expected issuance inputs. [@fig:graphical-abstract] traces both paths.

::: {.definition #def:resolution-request title="Selected resolution inputs"}
A resolution request contains a canonical envelope $c$ and a selected registry $S$. A typed record request also carries a graph $G$ bound to $S$. The caller supplies expected digests for the selected snapshots and chooses an instant $t$ at which the registry must be fresh. The lookup uses the decoded scope and value. The application determines who supplies trusted digests and what a returned record permits.
:::

The lookup in [@def:scoped-lookup] selects at most one UUID and callsign from an admitted registry. The optional graph joins that UUID to a typed record and its outgoing links, as specified in [@eq:project-resolution]. A pin is an expected SHA-256 digest of admitted canonical bytes. A match establishes agreement with the selected content. The application establishes trust in the source of the pin and determines what the lookup permits under [@def:pin-authority]. End-to-end design motivates placing that decision with the application. The Update Framework illustrates how signed metadata can establish the authority of distributed content digests. [@saltzer1984; @tuf]

### Contributions and evidence {#scope-contributions .unnumbered .unlisted}

1. **A byte protocol with explicit assumptions.** We specify injective message framing, deterministic HMAC truncation, reversible surfaces, and public checksum verification. We derive collision and guessing bounds for stated ideal and PRF experiments and separate the value space from its encoding length. [@thm:frame-injective; @prop:surface-round-trip; @prop:prf-issuance-bound]
2. **A model of selected views.** We define the least roster closed under the requested records' outgoing dependencies. Two packaging choices preserve the same typed records and can expose different registry bindings. We describe these differences using explicit status outcomes, a declared candidate catalogue, and a prior over it. [@thm:portfolio-least-closure; @prop:portfolio-resolution; @thm:report-refinement]
3. **A replayable output and evaluation.** A portfolio applies the same ordered envelopes to independently pinned views at one UTC instant. Canonical JSON carries the full records and digests, and a reproducible PNG summarizes the outcomes. The evidence includes an independent vector oracle, known-answer cases, rejection tests, and fixed-input replays. The timing study separates decoding, admission, and exact lookup so that performance conclusions have a declared workload and runtime. [@fig:graphical-verification; @tbl:conformance-evidence; @tbl:lookup-phases]

### Reading paths {#scope-reading-paths .unnumbered .unlisted}

Begin with the [codec](#codec-methods), [registry](#registry-methods), and [typed graph lookup](#typed-graph-resolution) for the reusable procedure. [Portfolios](#callsign-portfolios) explains view selection, comparison, and export verification. [Information](#information-representation-and-side-information), [trust](#cryptographic-evidence-and-trust-boundaries), and [evaluation](#evaluation-and-reproducibility) state the assumptions and evidence for the claims.

The later [Harbor case](#worked-example-harbor-access-survey) applies these operations to a fictional project and two exact document revisions. The [Workshop](#supplement-workshop), [Archive](#supplement-archive), and [Seed Library](#supplement-seedbank) replays use separate record sets. The manuscript heading index supplies another dataset, including a full envelope for the [disclosure subsection](#measuring-the-disclosure-of-a-lookup-report) shown as LEAK in the opening plates.

The package, protocol specification, fixtures, and render sources are intended for public release. [docxology/CallSigner](https://github.com/docxology/CallSigner)
