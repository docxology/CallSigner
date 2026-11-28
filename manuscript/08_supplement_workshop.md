# Workshop Calibration and the certificate shared by two task handoffs `(WORKSHOP/buu8)` {#supplement-workshop}

A fictional workshop calibrates a bench scale and then releases it for use. The laboratory needs the calibration task and certificate. The operations team needs the release task, the same certificate, and the release memo that quotes it. This example asks which records travel with each handoff and whether the recipient can substantiate the citation.

The project has scope `workshop/3`. Its seven records are in [@tbl:workshop-records]. Read each task's outgoing links to find the documents it uses and its assigned team. The certificate's author link keeps LAB in the release view because RELEASE uses the certificate. The same CERTIFICATE envelope resolves to the same document UUID in all three columns.

| Callsign | Record kind | Role and outgoing links |
| --- | --- | --- |
| WORKSHOP | Project | Contains the two tasks, two documents, and two teams. |
| CALIBRATE | Task | Assigned to LAB. Uses CERTIFICATE. |
| RELEASE | Task | Assigned to OPERATIONS. Uses CERTIFICATE and MEMO. |
| CERTIFICATE | Document | Bench scale certificate. Authored by LAB. |
| MEMO | Document | Scale release memo. Authored by OPERATIONS. |
| LAB | Entity | Calibration laboratory. |
| OPERATIONS | Entity | Workshop operations team. |

: The full registry binds all seven callsigns. The graph records the containment, task assignments, document use, and authorship claims. The quoting relationship connects two text revisions through a separate receipt. {#tbl:workshop-records}

MEMO at `release-basis` quotes CERTIFICATE at `reference-mass`.

> The reference mass for the bench scale is 2.000 kg.

The receipt pins the two source files by SHA-256. The MEMO digest begins `1c6106d5b2ca` and the CERTIFICATE digest begins `3d384526d317`. Replay checks the exact quotation at both headings and the source link in the memo. It then requires both document identities, their author records, the project, and the release task with its document-use and assignment edges in the selected graph. These checks substantiate the relationship for the chosen fixture and document bytes. The team entries record authorship claims about the documents.

**Portfolio result.** FULL includes all seven records. CALIBRATION starts at CALIBRATE and selects its four-record closure, including WORKSHOP. RELEASE starts at RELEASE and retains six records. Each task view pairs the reduced graph with a registry for the same member set. The citation verifies in FULL and RELEASE. CALIBRATION lacks the typed RELEASE, MEMO, and OPERATIONS records.

```{=latex}
\clearpage
```

![Workshop at 2026-11-21 12:00 UTC. Rows are exact envelopes for the seven named records. FULL, CALIBRATION, and RELEASE yield seven, four, and six typed rows respectively. Both paired task views keep CERTIFICATE and LAB. The release citation verifies in FULL and RELEASE. The canonical replay PNG is 932 by 676 pixels with SHA-256 beginning 30c4aa64c362.](../output/figures/supplement-workshop-presentation.png){#fig:supplement-workshop width=92%}

**Reproduce the handoff.** From the package root, with CallSigner installed, run the commands below. The first writes the document revisions, the three pinned snapshot pairs, the ordered export input, the receipt, and the exact JSON and PNG. The second checks each file against the published fixture. Use a fresh directory for `--emit`.

~~~sh
python examples/case_portfolios/replay.py workshop --emit build/workshop
python examples/case_portfolios/replay.py workshop --verify build/workshop
~~~

For a concrete probe, the exact release envelope is shown below. Its row is typed in FULL and RELEASE and absent in CALIBRATION. The other six envelopes, including the voice and emoji surfaces, are in `portfolio.input.json`. The receipt supplies all file digests and the full citation check for each column. Use the canonical PNG in `manuscript/figures/supplement-workshop.png` to check the image digest. [@fig:supplement-workshop] presents the checked JSON outcomes for reading.

~~~text
cs1:workshop:3:b:87wzb37x48y84zogmhq5eimhcr:mr9rm7
~~~

```{=latex}
\FloatBarrier
```
