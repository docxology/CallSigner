# Build the CallSigner manuscript

The paper presents the codec, information bounds, registry, and graph method. Its Harbor case follows an executable project across tasks, documents, and entities. Source sections and bibliography live in `manuscript/`.

The manuscript has no dependency on the template at codec runtime. Rendering uses the supported combined PDF and HTML APIs from a separately selected, clean `docxology/template` scratch worktree. Do not modify or reset a canonical template checkout to obtain a rendering environment. Use a reviewed Git worktree and pin the exact template commit. The producer creates a bounded disposable project under that scratch worktree's explicitly Git-ignored `projects/working/` lane, copies the manuscript inputs independently, and uses the template's conventional project layout. It does not modify tracked template files or the canonical template checkout. Source rendering fails when either worktree is dirty, an expected commit differs, a required dependency is missing, a supplied report has the wrong source commit, or source changes during the build.

## Source preflight

This command uses only the Python standard library. It validates the fixed section roster, bibliography keys, nonempty metadata, format switches, and unresolved tokens without importing template code or requiring TeX:

```sh
python scripts/render_manuscript.py --check
```

`manuscript/config.yaml` intentionally uses JSON syntax, which is valid YAML, so the independent preflight can parse it with the Python standard library. The native renderer reads it through its usual YAML loader.

## Cover and DOI metadata

The cover takes its publication identifier from `publication.doi` in `manuscript/config.yaml`. Leave it as `null` and set `publication.doi_status` to the display text for an unassigned DOI. After assignment, place the bare DOI in `publication.doi`. The cover uses the assigned value and links to the DOI Foundation resolver, and the combined HTML adds `citation_doi` metadata. This renderer accepts ASCII suffixes made of letters, digits, dashes, periods, underscores, slashes, semicolons, parentheses, colons, and plus signs, up to 100 characters. [DOI Foundation handbook](https://www.doi.org/doi-handbook/html/)

## Heading callsigns

The manuscript demonstrates CallSigner using enrolled section and subsection records. All seventeen main sections and fifty subsections have a visible short callsign, an exact envelope, and a stable HTML anchor. The graph resolves each heading as a document in the manuscript project. The index records which main section contains each subsection in the authored hierarchy. The cover introduces the general workflow and the fictional Harbor project. The links below it open a full-size copy, the three graphical plates, and a selectable example that resolves an authored subsection. Each enrolled heading in the combined and section HTML pages adds its catalog number and first two Emoji16 symbols to the callsign word. The standalone Workshop, Archive, and Seed Library supplement headings use their own project callsign prefixes and scopes. Their separate replay bundles supply the complete envelopes. The lookup supplement that follows them is enrolled in the catalog as LOOKUP with six subsections. Its heading lines live in `scripts/templates/08_supplement_lookup.md.in`, so change a label there and regenerate the section. The local index offers the corresponding complete envelopes in Base32, voice, and emoji. Subsection labels in both editions use a callsign word followed by a slash and four actual z-base-32 payload symbols, as in `LEAK/whyt`. The PDF uses native section numbers. The opening plates illustrate the catalog coordinate and two emoji symbols for LEAK. The offline reading replay compares three checked inputs and serves the package-generated canonical JSON and exact PNG. [Heading index fixture and commands](../examples/heading-index/README.md)

## Rendering prerequisites

Use Python 3.12 or newer with the pinned template's rendering dependencies installed. The template's existing environment can be used if its interpreter resides on the admitted vault device. The build records its actual interpreter and selected dependency versions. The required native tools are `pandoc`, `pandoc-crossref`, `xelatex`, `pdfinfo`, `pdftotext`, `pdftoppm`, and `pdfimages`. Use a `pandoc-crossref` binary that matches the installed Pandoc API. The script preserves tool invocation names, including the `xelatex` symlink name that selects the LaTeX format, and separately records resolved executable paths. The script performs no dependency installation or network acquisition. TeX packages required by the pinned template and this manuscript preamble, including `fvextra`, `xurl`, and `microtype`, must already be present.

## Numbering and figures

Author definitions, propositions, and theorems as labelled fenced Divs, for example `::: {.definition #def:example title="Example contract"}`. Use `def:`, `prop:`, and `thm:` to match the pinned template's pre-render citation vocabulary. Its `formalism.lua` assigns consecutive numbers per kind and resolves `[@def:example]` references before bibliography processing. Use `$$ {#eq:example}` at the closing display delimiter and `: Descriptive caption. {#tbl:example}` after a table. Use a standalone Markdown image with a descriptive caption, a source like `../output/figures/example.png`, and attributes like `{#fig:example width=95%}`. Use lower-case ASCII labels with hyphens. References identify labels so inserting an item updates its number and every reference.

Figure inputs live in `manuscript/figures/`. The native title page takes `figures/cover.png` and its alternative text from `paper.cover`. Three numbered, independently readable plates follow in the order declared by `paper.frontmatter`. Each source has one heading and one local captioned PNG. The PDF places the cover, graphical abstract, worked Harbor plate, and portfolio comparison and export plate on pages 1–4, then opens the contents on page 5. The combined HTML preserves that order and offers full-size figures. Editable diagram sources and PNG regeneration instructions live in [the figure source guide](figures/README.md). The producer verifies the declared input inventory and stages independent copies into the template's `output/figures/` layout. Keep `output/figures/` beside `output/web/` when serving or moving the HTML edition.

Preflight refuses duplicate labels, unresolved numbered references, reordered plates, and missing or extra figure files. Native verification checks the opening order in both formats, the compiled LaTeX equation, figure, and table labels, formalism titles in the PDF text, and displayed numbers and link destinations in the combined and section HTML pages. The PDF preamble sets 0.58-inch horizontal and 0.62-inch vertical margins and dark red hyperlinks, including citations and cross-references. The producer applies a compact web gutter and matching link palette to the combined and section pages before export. The render receipt records the verified opening, numbering map, and styled page count. Inspect the page rasters for figure legibility and browser-test the local images and navigation before delivery.

The Harbor tables and graph use [the checked project fixture](../examples/project/README.md). Run its generator with `--check` as part of the package gate. The worked supplement uses the [structured portfolio export](portfolio-export.md) to render an exact, hash-checked PNG for every example. Run the [supplement replay](../examples/supplement/README.md) before rendering the manuscript so the source figures match the program outputs. Replay the [standalone Workshop and Archive cases](../examples/case_portfolios/README.md) to verify their ordered lookups, citation receipts, and exact images. The checked-in supplement PNGs enter the declared image inventory as canonical sources. The renderer uses Pillow from the template environment to produce grayscale presentation copies in `output/figures/`. Use the PNGs in `manuscript/figures/` to reproduce the published structured-export digests. Their byte reproducibility uses the package PNG profile, independent of the native PDF and HTML build toolchain. The information budget figure reports byte accounting and the collision figure reports an analytical bound. Keep both numerical illustrations separate from measured timing in the evidence appendix.

Offline HTML also requires the exact `mathjax` 4.0.0 and `@mathjax/mathjax-newcm-font` 4.0.0 packages declared in the pinned template's package files. A new source worktree often lacks its ignored `node_modules/`. Pass `--assets-from` with an existing local template checkout to copy only those packages' required files into the scratch worktree's Git-ignored dependency directory. The source checkout is read only. Copies are independent ordinary files; symlinks, conflicting existing files, unsupported versions, and excessive closure size are refused. The template's own local-asset producer separately checks lock identities and the reviewed loader SRI. This is reuse of installed bytes, not package installation or an authenticity claim about every file on the host. The web producer resolves MathJax's bundled dynamic font path from the reading page before startup. This keeps calligraphic and other deferred glyph ranges available when the full edition is served beneath a local path. The final export verifies the template's MathJax manifest against the staged package inventory and lockfile, then checks the manifest-listed file bytes and rejects unlisted assets in that directory.

For a conventional local build from the CallSigner root, replace both commit values with independently reviewed full SHA-1 object IDs:

```sh
/path/to/template-environment/bin/python scripts/render_manuscript.py \
  --template /path/to/clean/template-worktree \
  --template-commit TEMPLATE_COMMIT \
  --assets-from /path/to/existing/template-checkout \
  --source-commit CALLSIGNER_COMMIT \
  --output build/manuscript \
  --raster
```

The output directory must be new or empty. Paths are resolved before containment checks, so `..` or a symlink alias cannot select the manuscript source or the pinned template source as an output. Preserve a failed build for diagnosis and choose a fresh output directory for a retry. In-repository output must be Git-ignored. An explicitly selected output outside the source worktree is also supported, including a governed run's own outputs directory.

In GitVault, run this as a bounded offline test/build gate with a truthful launch intent, `--classification test`, **`docxology/template` as the leased repository**, the selected template scratch worktree as the source/cwd, and a hard duration bound. That lease covers the scratch template's ignored runtime writes. The CallSigner source is consumed read only and checked by exact clean commit plus full tracked-file hashes before and after the build. Follow the vault's current source-mode recipe when its pinned launcher lacks the test classification. Select the run's own outputs directory with `--output`; a thin qualified wrapper may expand `GITVAULT_EXECUTION_OUTPUT` for this argument. Copying the reviewed final output into the canonical CallSigner `build/` belongs to a later short CallSigner publication lease. Do not wrap the full build in that low-level publication lease. The test runner owns network denial and process-tree cleanup; local-asset selection is not a substitute for that sandbox.

The disposable project is local runtime state inside the ignored scratch template lane; it must never be staged in the public template Git index. Its `manuscript/` directory contains exact copies of the source sections and the generated execution-evidence appendix, so the template can bind one conventional input root. The native output is conventional `output/pdf`, `output/web`, and `output/reports`. Final editions and consumed manuscript copies are then independently transferred to the requested output directory. PDF and HTML are enabled; slides, online review, steganography, and transmission bookends are disabled for this artifact. The preflight requires actual Boolean `false` for both disabled workflow features. HTML selects local assets and is rejected if remote scripts, styles, images, or CSS resource URLs remain. Ordinary bibliography links may still point to primary sources.

This producer is an ordinary standalone rendering client. If any `TEMPLATE_PUBLIC_REFERENCE_ROOT`, `TEMPLATE_PUBLIC_REFERENCE_COMMIT`, or `TEMPLATE_PUBLIC_REFERENCE_FINGERPRINT` variable nominates a separate native-public acceptance workflow, it refuses rather than pretending to supply that workflow's live custody owner. Its manuscript receipt is not a template native-public acceptance receipt.

## Generated lookup supplement

`manuscript/08_supplement_lookup.md` is generated. Its prose is `scripts/templates/08_supplement_lookup.md.in` and every measured number and table is filled from `experiments/lookup/evidence/measurements.json` by `python scripts/generate_lookup_evidence.py`. Edit the template, never the generated file. The generator stops if a comparison the prose states no longer holds in the receipt, and its `--check` mode fails when the section, the four lookup SVGs, or the research tables differ from the receipt. Captions say whether a figure is measured, analytic, or a proposed design.

## Binding test and benchmark evidence

Pass `--test-report build/evidence.json` to append a bounded JSON report. The report must be a strict JSON object with an exact `source_commit` field matching the source used for rendering. Duplicate JSON keys, invalid UTF-8, non-finite numbers, and reports above 64 KiB are refused. Include only public fixture/test results and non-secret environment metadata.

The producer records the supplied report's digest and includes its content as caller-supplied evidence. It does not run or certify the report's commands. No report means that the paper explicitly says measured execution evidence was not supplied; it does not invent test counts or benchmark results. A source commit alone does not establish that arbitrary reported metrics are correct, so the task's test receipts and review remain necessary.

## Outputs and review

The export tree contains `manuscript/` (consumed source copies and the evidence appendix), `output/pdf/callsigner_combined.pdf`, `output/web/index.html` and its local assets and section pages, `output/figures/`, the template composition report under `output/reports/`, optional `raster/` page images, and `render-receipt.json`. Raw TeX and compilation logs remain in the preserved ignored scratch project for diagnosis. Both successful and failed scratch projects are preserved for reviewed cleanup. The receipt binds:

- all tracked CallSigner source hashes and its clean source commit;
- the exact clean template commit and recorded origin identity;
- the exact independent staged manuscript hashes and its retained staging directory;
- the copied offline package closure identity, its verified web manifest, and the pinned package-lock digest;
- actual Python and native tool versions;
- the supplied test-report digest, when present;
- the SHA-256 and byte size of every exported regular file, including manuscript copies, the evidence appendix, composition reports, PDFs, complete local HTML assets, and optional rasters; the receipt itself is excluded to avoid a self-reference;
- page count and PDF text bounds.

The final artifact inventory rejects symlinks, escaping paths, and nonregular files anywhere in the export tree. Its coverage is the files exported at receipt creation time; files added by later reviewers are separate evidence and cannot borrow this producer's hashes.

The script rejects policy-relevant LaTeX log findings, missing or truncated PDF output, empty PDF pages, out-of-page text, inconsistent page counts, and remote or missing directly referenced HTML render assets. These checks cannot establish complete layout quality. Inspect every raster for clipped text, overlap, tiny table/code text, missing glyphs, and section transitions. The producer receipt explicitly leaves visual review pending. Retain the final PDF/HTML, producer receipt, source-bound gate receipt, and visual review result together; screenshots alone are not a source-binding receipt.

`SOURCE_DATE_EPOCH` is set from the CallSigner source commit. This reduces ambient time dependence; no cross-platform byte-identical PDF claim is made. PDF layout can depend on TeX, fonts, Pandoc, and template versions. The recorded build is an observation under those versions.

Keep build output ignored and do not commit environments, raw logs, page rasters, or the scratch template project. Before retiring that worktree, account for its ignored asset copies and project directories through the vault's reviewed cleanup route. A private repository may retain a selected final PDF and compact receipt through an explicitly reviewed artifact path, but the default producer does not copy generated bytes into tracked source. No build publishes a release, deposits a manuscript, or changes repository visibility.
