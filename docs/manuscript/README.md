# CallSigner manuscript

Read the [abstract](../../manuscript/00_abstract.md) and [scope](../../manuscript/01_scope.md) for the paper’s claims and boundaries. The [Harbor case](../../manuscript/04_project_case.md) traces the method through a worked project. The [evaluation](../../manuscript/06_evaluation.md) and [discussion](../../manuscript/07_discussion.md) explain the evidence and limitations.

The opening plates present generic capacities rather than one project. Trace [the lookup pipeline](../../manuscript/00_graphical_abstract.md), see [the files and command to send](../../manuscript/00_graphical_handoff.md), and review [the illustrative result grid](../../manuscript/00_graphical_verification.md). Worked examples live in the [case chapter](../../manuscript/04_project_case.md) and in the standalone supplement projects. The [portfolio chapter](../../manuscript/04_portfolios.md) shows how to assemble the Field copy.

The native manuscript stays in the root `manuscript/` directory. Its [edition configuration](../../manuscript/config.yaml), [bibliography](../../manuscript/references.bib), and [heading index replay](../../examples/heading-index/README.md) identify the inputs used by the [renderer](../../scripts/render_manuscript.py). Changes to manuscript sections belong alongside the abstract.

From the repository root, run `python scripts/render_manuscript.py --check` for the standard-library source preflight. For the rendered PDF and HTML, follow the pinned Template build and review the generated edition alongside its receipt. [Native validation](../testing.md) · [Pinned build](../manuscript-build.md) · [Output review](../manuscript-build.md#outputs-and-review)

The release and deposit checklist covers the source commit, package archives, reviewed edition, and deposit metadata. [Publication checklist](../publication/README.md) · [Documentation index](../README.md)

The repository-standard manuscript view under `docs/manuscript/`
(`config.yaml`, `references.bib`, `standard_overview.md`) summarizes the
interfaces of the current development software. This overview follows the
software version. The [published paper](../../manuscript/config.yaml) keeps
its edition, publication date and DOI.
