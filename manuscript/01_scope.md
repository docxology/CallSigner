# Compact codes for work handoffs and selected lookup `(SCOPE)` {#scope-and-contribution}

A reference may travel in a message, a document, or an application record. CallSigner supplies a portable envelope and a local lookup procedure for the recipient's selected data. The same envelope can be decoded independently of those data and used wherever the application accepts a text reference.

An issuer uses `callsigner derive` with a 32-byte seed, namespace, epoch, and UUIDv7. The codec renders the scoped value as proquints, z-base-32, or emoji. `callsigner decode` validates the canonical envelope and recovers its context and value. `callsigner expand` resolves a binding in a pinned registry. `callsigner project resolve` adds a graph bound to that registry, with typed records and declared relationships. The corresponding Python APIs are `derive`, `decode`, `Registry.expand`, and `ProjectGraph.resolve`. A seed holder can separately reproduce the derivation. [@fig:graphical-abstract]

::: {.definition #def:resolution-request title="Selected resolution inputs"}
A resolution request contains an envelope $c$ and a selected registry $S$. A graph request also carries the selected graph $G$. A CLI request supplies a digest for each selected file and evaluates freshness at an explicit or runtime-selected instant $t$. The request's application context determines how the caller obtains those pins and what action a successful result permits.
:::

The methods specify byte framing, canonical envelopes, snapshot admission, and the graph join. Each registry supplies at most one binding for an admitted scoped value, and each bound graph supplies at most one typed record per UUID. Digest comparison establishes content agreement under the caller's pin. Publisher identity, a live speaker's identity, exact document bytes, and application permissions each require their own evidence. [Objects and authorities](#model-and-assurance) · [Codec](#codec-methods) · [Registries](#registry-methods) · [Typed graph lookup](#typed-graph-resolution) [@def:resolution-request] [@def:scoped-lookup] [@def:pin-authority] [@tbl:security-boundaries]

A selected view determines how much context a recipient can recover. A callsign portfolio can retain the dependencies of selected records. `callsigner portfolio export` evaluates a fixed set of envelopes across selected registry and graph pairs and writes ordered results in canonical JSON with a reproducible PNG. `callsigner portfolio verify` checks the exact output digests and the metadata's binding to the PNG. Editorial evidence binds a document identity to exact revisions, a locator, and a quotation. [Selected views and exports](#callsign-portfolios) · [Citation evidence](#citation-evidence-method) · [Testing and reproducibility](#evaluation-and-reproducibility) [@def:callsign-portfolio] [@fig:graphical-verification]

After the methods and evaluation, the Harbor case applies these contracts to linked work records and a citation. The optional supplements replay a shared workshop certificate, an archive custody handoff, and two protocol revisions in a seed library. The lookup supplement compares exact and experimental lookup structures. [Harbor](#worked-example-and-typed-project-context) · [Workshop](#supplement-workshop) · [Archive](#supplement-archive) · [Seed Library](#supplement-seedbank) · [Lookup evaluation](#supplement-lookup) [@fig:graphical-case]

This manuscript also enrolls its own headings as document records. The two optional commands below resolve the disclosure subsection and compare it across Full, Main graph, and Main paired. Those views return a typed document, a registry binding only, and an in-scope miss, respectively. The displayed label `LEAK/whyt` includes the first four symbols of the z-base-32 payload. The HTML heading also shows its catalog coordinate and two emoji payload symbols. The replay uses the complete envelope. [Disclosure from lookup outcomes](#measuring-the-disclosure-of-a-lookup-report)

~~~sh
python examples/heading-index/replay.py resolve \
  cs1:manuscript:1:b:whytob9idbxp7fewzh57hohmay:zchqv7
python examples/heading-index/reading_demo.py compare \
  cs1:manuscript:1:b:whytob9idbxp7fewzh57hohmay:zchqv7
~~~
