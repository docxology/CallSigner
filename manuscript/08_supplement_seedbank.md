# Seed Library Exchange and one lookup, four ways `(SEEDBANK/ib7j)` {#supplement-seedbank}

A fictional seed library tests each lot for germination before listing it in a shared catalog. The grower circle owns the germination protocol, which has two revisions. The catalog stewards own the listing rules, which quote the current revision. This example asks two questions. Which records travel with each task? And does a lookup give the same answer when it runs through an optional index as when it runs through the registry's own dictionary? The example is a standalone sample project with its own scope, fixtures, citation receipt, and replay commands.

The project has scope `seedbank/2`. Its eight records are in [@tbl:seedbank-records]. This fixture assigns separate UUIDs and callsigns to the two protocol revisions. Within the selected Seed Library views, the revision 1 envelope resolves to its own record in FULL and misses in both task views. The listing's citation names revision 2 and binds its exact file bytes.

| Callsign | Record kind | Role and outgoing links |
| --- | --- | --- |
| SEEDBANK | Project | Contains the two tasks, three documents, and two teams. |
| GERMINATE | Task | Assigned to GROWERS. Uses PROTOCOL2. |
| CATALOG | Task | Assigned to STEWARDS. Uses PROTOCOL2 and LISTING. |
| PROTOCOL1 | Document | Germination protocol, revision 1. Authored by GROWERS. No task uses it. |
| PROTOCOL2 | Document | Germination protocol, revision 2. Authored by GROWERS. |
| LISTING | Document | Catalog listing rules. Authored by STEWARDS. |
| GROWERS | Entity | Grower circle. |
| STEWARDS | Entity | Catalog stewards. |

: The full registry binds all eight callsigns. Neither task uses the superseded revision, so it appears only in the full view. {#tbl:seedbank-records}

LISTING at `listing-basis` quotes PROTOCOL2 at `viability-threshold`.

> A lot is listed only when at least 80 of 100 sampled seeds germinate.

The receipt pins the two source files by SHA-256. The LISTING digest begins `86538281e59d` and the PROTOCOL2 digest begins `85b96a375a49`. Replay checks the quotation at both headings and the source link in the listing rules, then requires the typed roles and edges in each selected graph.

**Portfolio result.** FULL includes all eight records. GERMINATION starts at GERMINATE and keeps four: the task, PROTOCOL2, GROWERS, and the project. CATALOG starts at CATALOG and keeps six, adding LISTING and STEWARDS. PROTOCOL1 is absent from both task views. The citation verifies in FULL and CATALOG. GERMINATION lacks the typed CATALOG, LISTING, and STEWARDS records, so its citation result is `unavailable`.

```{=latex}
\clearpage
```

![Seed Library Exchange at 2026-11-24 12:00 UTC. Rows are exact envelopes for the eight named records. FULL, GERMINATION, and CATALOG yield eight, four, and six typed rows. The superseded PROTOCOL1 revision is typed only in FULL. The listing citation verifies in FULL and CATALOG. The canonical replay PNG is 932 by 733 pixels with SHA-256 beginning 1f1e2436a16e.](../output/figures/supplement-seedbank-presentation.png){#fig:supplement-seedbank width=92%}

**One lookup, four paths.** For each column, replay resolves all eight row envelopes four ways and writes `lookup-comparison.json`. The first path is the exact lookup of [@def:exact-membership]. The second and third use the experimental sidecars of [@def:candidate-window]: a sorted table, and a piecewise-linear rank model with its verified window. The fourth offers a sidecar that cannot be used for that registry. In this fixture it is the sidecar built for the neighbouring column's snapshot, and admission refuses it with the diagnostic `stale-parent`. The resolver then answers all eight lookups through the exact path, as [@prop:fallback-equivalence] requires. Replay fails unless the four paths return the same identity or the same miss for every row. The two admitted sidecars answer every lookup with no fallback and no audit mismatch. The index is experimental and outside the installed package, and [@tbl:lookup-decision] records why it stays there.

**Reproduce the comparison.** From the package root, with CallSigner installed, run the commands below. The first writes the document revisions, the three pinned snapshot pairs, the export input, the receipt, the lookup comparison, and the exact JSON and PNG. The second checks each file against the published fixture. Use a fresh directory for `--emit`.

~~~sh
python examples/case_portfolios/replay.py seedbank --emit build/seedbank
python examples/case_portfolios/replay.py seedbank --verify build/seedbank
~~~

The exact catalog-task envelope is shown below. Its row is typed in FULL and CATALOG and absent in GERMINATION. The other seven envelopes, including the voice and emoji surfaces, are in `portfolio.input.json`. The receipt supplies all file digests and the full citation check for each column. Use the canonical PNG in `manuscript/figures/supplement-seedbank.png` to check the image digest. [@fig:supplement-seedbank] presents the checked JSON outcomes for reading.

~~~text
cs1:seedbank:2:b:nhxk7ph5szx5dnj53zkkqg8jjw:2hjae5
~~~

```{=latex}
\FloatBarrier
```
