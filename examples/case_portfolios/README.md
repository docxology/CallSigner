# Standalone portfolios with document citations

Each synthetic case has its own issuance seed, scope, project, two tasks, two documents, two team entities, and one passage citation. Each defines its complete graph and the selection rule for every column in its own `case.json`.

| Case | Scope | What the selected views demonstrate |
| --- | --- | --- |
| [Workshop Calibration](../../manuscript/08_supplement_workshop.md) | `workshop/3` | Two task closures share the certificate and its author. The release view retains enough typed evidence to verify the citation. |
| [Community Archive Release](../../manuscript/08_supplement_archive.md) | `archive/4` | The same four typed custody records can be paired with all seven bindings or four bindings. This changes whether publication references return UUIDs or miss. |
| [Seed Library Exchange](../../manuscript/08_supplement_seedbank.md) | `seedbank/2` | Two revisions of one protocol are separate records. Each lookup is answered through the exact path and through optional experimental sidecars, including one that admission refuses, with identical results. |

Install CallSigner, then run from the repository root with any case name.

```sh
python -m pip install .
python examples/case_portfolios/replay.py workshop --check
python examples/case_portfolios/replay.py archive --check
python examples/case_portfolios/replay.py seedbank --check
python examples/case_portfolios/replay.py workshop --emit build/workshop
python examples/case_portfolios/replay.py workshop --verify build/workshop
callsigner portfolio export build/workshop/portfolio.input.json --output-dir build/workshop-export
```

Each case contains the checked canonical `portfolio.json`, its `receipt.json`, and the exact `documents/` bytes. The replay emits those files with the canonical PNG, all numbered registry and graph snapshots, and the CLI export input. Use a fresh directory for each `--emit` and each CLI export. The receipt pins all emitted files except itself and records each column's citation outcome. `--verify` reconstructs the case and compares each expected bundle file byte for byte. [Workshop PNG](../../manuscript/figures/supplement-workshop.png) · [Archive PNG](../../manuscript/figures/supplement-archive.png) · [Seed Library PNG](../../manuscript/figures/supplement-seedbank.png)

The example checker pins both document bytes, finds their cited headings, checks the exact quotation and source link, and resolves the required roles and edges for each column. `unavailable` identifies typed records the column lacks. A changed document, invalid locator, or inconsistent relationship fails replay. The SHA-256 pins and public test seeds come from the checked fixtures. In an application, choose trusted pins and establish authorship or publisher identity with evidence appropriate to the workflow. [Evidence manifest helper](../../docs/research/evidence-manifest.md)

The Seed Library case also writes `lookup-comparison.json`. For each column it resolves every row four ways: through `Registry.expand_decoded`, through a sorted-table sidecar, through a piecewise-linear sidecar, and with a sidecar built for another snapshot. Admission refuses the last one with `stale-parent` and the exact path answers. Replay fails unless all four agree on every row. The sidecars come from `experiments/lookup/`, which the source distribution carries and the installed package does not, so run this case from a source tree. [Sidecar format](../../docs/research/sidecar-format.md)
