# Manuscript rendering

The [development overview](../manuscript/standard_overview.md) follows the
software version. Its [configuration](../manuscript/config.yaml) declares
one section and a [bibliography](../manuscript/references.bib).

For the standalone view, stage the contents of `docs/manuscript/` in the
working project's `output/manuscript/` directory inside an isolated
`docxology/template` checkout. Preserve `docs/manuscript/` itself for
source checks. Run the two stages from the template root with PDF and
HTML enabled, using a physical project directory named `CallSigner`.

```sh
python scripts/pipeline/stage_03_render.py --project working/CallSigner --skip-manuscript-hydration
python scripts/pipeline/stage_04_validate.py --project working/CallSigner
```

Inspect `output/pdf/CallSigner_combined.pdf` and `output/web/index.html`.
Retain the artifact manifest and validation and provenance reports with
the source tree and renderer revision. The overview has no generated
variables. Its staged text must match its tracked source byte for byte.

The [full paper](../../manuscript/config.yaml) has a separate publication
history. From the CallSigner repository, run
`python scripts/render_manuscript.py --check` and
`python scripts/check_publication.py`. Follow the [native rendering
guide](../manuscript-build.md) to rebuild that edition.
