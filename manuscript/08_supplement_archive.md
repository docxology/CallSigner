# Community Archive Release and the bindings a custody handoff reveals `(ARCHIVE/amje)` {#supplement-archive}

A fictional community archive prepares an exhibit label from an oral-history transcript. The archive custody team needs its curation task and the transcript. The curators also need the publication task and the exhibit text. This example compares two ways to package the same custody records and checks whether either package still exposes the publication identity. The example is a standalone sample project with its own scope, fixtures, citation receipt, and replay commands.

The project has scope `archive/4`. [@tbl:archive-records] shows the seven records and their graph relationships. CURATE and PUBLISH both use TRANSCRIPT, so that document has one identity across the custody and publication workflows.

| Callsign | Record kind | Role and outgoing links |
| --- | --- | --- |
| ARCHIVE | Project | Contains the two tasks, two documents, and two teams. |
| CURATE | Task | Assigned to ARCHIVISTS. Uses TRANSCRIPT. |
| PUBLISH | Task | Assigned to CURATORS. Uses TRANSCRIPT and EXHIBIT. |
| TRANSCRIPT | Document | Fictional oral-history transcript. Authored by ARCHIVISTS. |
| EXHIBIT | Document | Station clock label. Authored by CURATORS. |
| ARCHIVISTS | Entity | Archive custody team. |
| CURATORS | Entity | Exhibit curators. |

: The custody closure consists of ARCHIVE, CURATE, TRANSCRIPT, and ARCHIVISTS. Both custody columns carry those four typed records. The choice of registry determines whether the other three identities can still be expanded. {#tbl:archive-records}

EXHIBIT at `public-label` quotes TRANSCRIPT at `station-clock`.

> The old station clock chimed at noon.

The EXHIBIT digest begins `25f5369b4f54` and the TRANSCRIPT digest begins `21c46a885cd3`. The receipt binds the exact document bytes and the quotation at those two locators. Replay also checks the source link, the containment and authored-by edges, and the publication task's assignment and use of both documents. The citation verifies in FULL. In both curation columns the typed PUBLISH, EXHIBIT, and CURATORS records are unavailable, so those columns cannot substantiate the citation.

**Portfolio result.** CURATE GRAPH pairs the four typed custody records with all seven bindings. PUBLISH, EXHIBIT, and CURATORS each return a UUID without a typed record. CURATE PAIRED keeps those same four typed records and only their four registry bindings. The three publication probes now miss the registry. A prior recipient with a full registry still has its copy of those bindings.

```{=latex}
\clearpage
```

![Archive at 2026-11-21 12:00 UTC. FULL has seven typed cells. CURATE GRAPH has four typed cells and three registry-only cells. CURATE PAIRED has the same four typed cells and three absent cells. Both custody columns lack the typed publication records required by the citation. The canonical replay PNG is 932 by 676 pixels with SHA-256 beginning fd2e376594f6.](../output/figures/supplement-archive-presentation.png){#fig:supplement-archive width=92%}

**Reproduce the handoff.** From the package root, with CallSigner installed, emit and verify the selected snapshots, the citation receipt, the document bytes, the canonical JSON, and the PNG. Use a fresh directory for `--emit`.

~~~sh
python examples/case_portfolios/replay.py archive --emit build/archive
python examples/case_portfolios/replay.py archive --verify build/archive
~~~

For a concrete probe, the exact publication envelope is shown below. It returns a typed task in FULL, a UUID binding without a typed record in CURATE GRAPH, and an in-scope miss in CURATE PAIRED. Its row is typed only in FULL, while the four custody records are typed in every column. The other six envelopes, including the voice and emoji surfaces, are in `portfolio.input.json`. The receipt supplies all file digests, both text revisions, and the citation check for each column. The canonical artifact for the image check is `manuscript/figures/supplement-archive.png`. [@fig:supplement-archive] presents the checked JSON outcomes for reading.

~~~text
cs1:archive:4:b:yjeccq11uoosc4usd449nso11r:45cndk
~~~

```{=latex}
\FloatBarrier
```
