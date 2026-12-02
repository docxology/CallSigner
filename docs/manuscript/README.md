# CallSigner manuscript

Read the [abstract](../../manuscript/00_abstract.md) and [scope](../../manuscript/01_scope.md) for the paper’s claims and boundaries. The [Harbor case](../../manuscript/04_project_case.md) traces the method through a worked project. The [evaluation](../../manuscript/06_evaluation.md) and [discussion](../../manuscript/07_discussion.md) explain the evidence and limitations.

The native manuscript stays in the root `manuscript/` directory. Its [edition configuration](../../manuscript/config.yaml), [bibliography](../../manuscript/references.bib), and [heading index replay](../../examples/heading-index/README.md) identify the inputs used by the [renderer](../../scripts/render_manuscript.py). Changes to manuscript sections belong alongside the abstract.

From the repository root, run `python scripts/render_manuscript.py --check` for the source preflight. For the rendered PDF and HTML, follow the [pinned build procedure](../manuscript-build.md) and its [output review](../manuscript-build.md#outputs-and-review). The [native validation guide](../testing.md) covers the full source checks. [Documentation index](../README.md)
