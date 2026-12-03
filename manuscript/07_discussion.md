# Interpreting the evidence and choosing a deployment `(DEPLOY)` {#interpretation-and-deployment}

## What CallSigner builds on `(SOURCES/y96s)` {#relationship-to-the-literature}

The contribution lies in how the pieces compose. Established primitives give a deterministic scoped value, reversible representations, and content digests. CallSigner specifies how a recipient combines a code with independently selected snapshots and compares what different handoffs expose. [@tbl:scholarly-boundaries] connects the existing literature to the question each component addresses.

| Literature | Question it addresses | Role in CallSigner |
| --- | --- | --- |
| HMAC and PRF analysis [@rfc2104; @bellare1996; @bellare2006; @gazi2014] | What can a bounded observer distinguish or predict about a keyed function? | Frame and truncate the HMAC output. Keep the computational assumption explicit in [@prop:prf-issuance-bound]. |
| Proquints, z-base-32, and Bech32m [@proquint; @zbase32; @bech32m] | How can exact bytes be carried and checked in public? | Use canonical payloads and the defined polymod input. Evaluate human transcription under a separate channel model. |
| JSON canonicalization and hash naming [@rfc8785; @rfc6920] | How do independent readers refer to the same data? | Normalize a closed schema and compare independent digest pins. |
| Web Linking, PROV-DM, and CiTO [@rfc8288; @prov2013; @shotton2010cito] | How does a reader distinguish relation type, attribution, and reason for a citation? | Join typed local records on UUIDs. The citation occurrence supplies its own anchors and purpose. |
| Finite closure and quantitative information flow [@tarski1955; @shannon1948; @smith2009; @alvim2012] | Which dependencies must remain and what can a reported result reveal? | Compute a least roster and analyze the report under an explicit catalogue, prior, and observation model. |
| End-to-end design and trusted updates [@saltzer1984; @tuf] | Which application holds the authority, key, or previous state needed for a stronger claim? | Carry selected evidence to the caller's publisher, rollback, and authorization policy. |

: Literature organized by the question each source helps answer. The implementation and the stated assumptions determine which claims the example can support. {#tbl:scholarly-boundaries}

An application that needs a proof of keyed evaluation for a verifier without the seed faces a different primitive choice. A verifiable random function supports proof verification under a public key [@rfc9381]. An oblivious PRF addresses a client's need to hide its input from the key holder during interactive evaluation [@rfc9497]. The reference CallSigner derivation runs locally with both the seed and frame available. A reader given only the envelope and snapshots checks an enrolled mapping. These are three different distributions of input knowledge and verification authority.

## Count issuances and check what files disclose `(POLICY/8xo4)` {#what-the-deployment-has-to-count-and-disclose}

For issuance, count distinct framed inputs within each lookup scope. Budget the reserve term over the total. [@eq:scope-collision-budget] explains why the number of potential collisions can fall when separate dictionaries receive separate scopes, while the number of potential reserved outputs scales with the whole issuance workload. This relation concerns scoped storage. Authorization requires the application's own credentials and policy.

For disclosure, inventory the data delivered with each handoff. A bare envelope supplies its public context and a linkable key. The same envelope plus a full selected registry can identify its UUID. A graph can disclose task relationships, authorship or assignment. A report that combines several handoffs can expose distinctions absent from an isolated report. [@tbl:prior-sensitive-disclosure] shows why even a fixed pair of handoff files admits different information estimates for readers with different prior knowledge. The privacy guidance in [@rfc6973] connects such exposure analysis to minimization, correlation, and separation of applications.

## One document ID can span several revisions `(REVISION/rsjm)` {#persistent-identity-and-document-evidence}

The graph records that PUBLISH uses GUIDE and CHECKLIST. The citation occurrence identifies where GUIDE cites CHECKLIST and why. The exact published checklist bytes require a third piece of information about the source revision. [@def:editorial-citation] and [@def:pin-authority] specify the related identity and digest inputs.

::: {.proposition #prop:document-revision-evidence title="A stable identity can span document revisions"}
Suppose an application assigns two external file revisions to the same document UUID, while the issuance inputs and the selected registry and graph are fixed. Resolving the envelope has the same result for both revisions. A verifier that needs their exact file bytes must also select and check evidence identifying the revision.
:::

**Argument.** The derivation takes the frame in [@eq:derivation-frame], which contains the UUID and public scope. Neither the derivation nor the selected lookup consumes the external file. Both revisions therefore induce the same inputs to [@eq:keyed-verdict] and [@def:scoped-lookup]. An exact file digest obtained through the caller's chosen authority gives a reproducible byte check at that boundary. The application separately verifies a locator or a quotation against those bytes.

## Choose an encoding for voice, text, or display `(CHANNEL/9uss)` {#channel-choice-and-interpretation}

The three encodings let an application choose among a short ASCII payload, pronounceable groups, and pictographic rendering. Current evidence covers length, canonical decoding, and behavior under the specified mutations. A usability study could give participants the same underlying values in different surfaces and measure transcription time and correction rates. Its protocol would also specify language, typography, noise, and assistive technology, since a surface's behavior depends on the channel.

A handoff receipt can record the envelope, both pins, and the evaluation instant. It can also record exact export bytes or a trusted PNG digest when the display artifact matters. Reader claims remain bounded by those choices. Opening a source, granting access, or authenticating a speaker requires the evidence and policy for that action.

## Choose files to share with a reference `(TAKEAWAY/85kg)` {#conclusion}

The same text reference can remain useful as a catalogue, document system, or task tracker exchanges different snapshots. Add a registry when the recipient needs an identity, a bound graph when they need typed records and links, and a portfolio when they need to compare views. Carry the relevant pins and evaluation instant with each handoff. Give revision, access, and counterparty decisions their own evidence and authority.

```{=latex}
\clearpage
```
