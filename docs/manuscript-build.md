# Build the CallSigner manuscript

The paper presents the codec, information bounds, registry, and graph method. Its Harbor case follows an executable project across tasks, documents, and entities. The [manuscript guide](manuscript/README.md) links the native sections, edition configuration and bibliography.

The manuscript has no dependency on the template at codec runtime. Rendering uses the supported combined PDF and HTML APIs from a separately selected, clean `docxology/template` scratch worktree. Do not modify or reset a canonical template checkout to obtain a rendering environment. Use a reviewed Git worktree and pin the exact template commit. The producer creates a bounded disposable project under that scratch worktree's explicitly Git-ignored `projects/working/` lane, copies the manuscript inputs independently, and uses the template's conventional project layout. It does not modify tracked template files or the canonical template checkout. Source rendering fails when either worktree is dirty, an expected commit differs, a required dependency is missing, a supplied report has the wrong source commit, or source changes during the build.

## Source preflight

This command uses only the Python standard library. It validates the fixed section roster, bibliography keys, nonempty metadata, format switches, and unresolved tokens without importing template code or requiring TeX:

```sh
python scripts/render_manuscript.py --check
```

`manuscript/config.yaml` intentionally uses JSON syntax, which is valid YAML, so the independent preflight can parse it with the Python standard library. The native renderer reads it through its usual YAML loader.

## Edition and DOI metadata

The `paper.version` field identifies the manuscript edition. With `paper.date` set to `auto`, the producer captures the UTC calendar date at the start of the build and uses it on both covers. The resolved date is recorded in the build receipt and in the staged render configuration. Pass `--edition-date YYYY-MM-DD` to replay a specific date for an automatic edition. A published edition must pin `paper.date` to an explicit calendar date so future builds retain the same edition date. [Edition configuration](../manuscript/config.yaml) · [Publication checklist](publication/README.md)

The cover takes its publication identifier from `publication.doi` in `manuscript/config.yaml`. Omit that field and set `publication.doi_status` to `Not assigned` while the version DOI is pending. Once Zenodo reserves the version DOI, put the bare DOI in `publication.doi` and the manuscript entry of `CITATION.cff`. The cover links to the DOI resolver, and the combined HTML adds `citation_doi` metadata. [Publication checklist](publication/README.md#publish-the-approved-edition)

## Heading callsigns

The manuscript enrolls eighteen main sections and fifty subsections as document records. Each has a short callsign, an exact envelope, and a stable HTML anchor. The heading index matches the manuscript order and records each subsection's parent. In both editions, subsection labels use a callsign word and four z-base-32 payload symbols, as in `LEAK/whyt`. The HTML headings add the catalog number and first two Emoji16 payload symbols. The PDF uses native section numbers. The local index supplies the complete z-base-32, voice, and emoji envelopes. [Heading index fixture and commands](../examples/heading-index/README.md)

The cover lists the inputs and results of the main CallSigner commands, followed by a public conformance specimen. The HTML links below it open the figures, contents, worked examples, and a separate lookup for manuscript headings. The heading lookup compares three checked inputs and serves the package-generated canonical JSON and exact PNG. Workshop, Archive, and Seed Library use their own callsign prefixes and scopes. Their separate replay bundles supply the complete envelopes. The lookup supplement is enrolled as LOOKUP with six subsections. Its heading lines live in `scripts/templates/08_supplement_lookup.md.in`, so change a label there and regenerate the section.

When changing an enrolled heading, update the corresponding title in [the catalog](../scripts/section_callsigns.py) and the authored heading together. For a title change, keep the existing source path, callsign, and anchor so a reader's saved link and full envelope still resolve. With CallSigner installed, emit the fixture to a fresh directory:

```sh
mkdir -p build
python examples/heading-index/replay.py emit build/heading-fixture
```

Review and copy the four emitted JSON files into `examples/heading-index/`. Then run `python examples/heading-index/reading_demo.py emit build/heading-reading` and review and copy its three outputs into the same tracked fixture directory. The source gate checks both replays. A title change can update the graph and comparison JSON digests while preserving the registry digest and exact comparison PNG. [Heading index replay](../examples/heading-index/README.md#identities-and-reproducibility)

## Rendering prerequisites

Use Python 3.12 or newer with the pinned template's rendering dependencies installed. The template's existing environment can be used if its interpreter resides on the admitted vault device. The build records its actual interpreter and selected dependency versions. The required native tools are `pandoc`, `pandoc-crossref`, `xelatex`, `pdfinfo`, `pdftotext`, `pdftoppm`, and `pdfimages`. Use a `pandoc-crossref` binary that matches the installed Pandoc API. The script preserves tool invocation names, including the `xelatex` symlink name that selects the LaTeX format, and separately records resolved executable paths. The script performs no dependency installation or network acquisition. TeX packages required by the pinned template and this manuscript preamble, including `fvextra`, `xurl`, and `microtype`, must already be present.

## Numbering and figures

Author definitions, propositions, and theorems as labelled fenced Divs, for example `::: {.definition #def:example title="Example contract"}`. Use `def:`, `prop:`, and `thm:` to match the pinned template's pre-render citation vocabulary. Its `formalism.lua` assigns consecutive numbers per kind and resolves `[@def:example]` references before bibliography processing. Use `$$ {#eq:example}` at the closing display delimiter and `: Descriptive caption. {#tbl:example}` after a table. Use a standalone Markdown image with a descriptive caption, a source like `../output/figures/example.png`, and attributes like `{#fig:example width=95%}`. Use lower-case ASCII labels with hyphens. References identify labels so inserting an item updates its number and every reference.

Figure inputs live in `manuscript/figures/`. The native title page takes `figures/cover.png` and its alternative text from `paper.cover`. The three single-page opening plates present the package's generic capacities: they decode a public conformance specimen into its scope, surface, checksum, and value; assemble the pinned files, expected digests, and UTC instant an offline lookup needs; and compare one code set across several selected snapshot pairs through the four documented outcomes. They occupy PDF pages 2–4, and the contents opens on page 5. In the portfolio chapter, the Field-copy illustration shows which records remain after following INSPECT's dependencies. The citation plate and Harbor worked chapter follow the core discussion. The combined HTML preserves that order and offers full-size figures. Keep the staged `output/figures/` beside `output/web/` when serving or moving the HTML edition. [Editable figures and regeneration](figures/README.md)

Preflight refuses duplicate labels, unresolved numbered references, reordered plates, and missing or extra figure files. Native verification checks the opening order in both formats, the compiled LaTeX equation, figure, and table labels, formalism titles in the PDF text, and displayed numbers and link destinations in the combined and section HTML pages. The PDF preamble sets 0.47-inch horizontal and 0.50-inch vertical margins, tighter paragraph spacing on the title page, and dark red hyperlinks. The producer widens the web reading column to 60 rem, scales the gutters to the viewport, and uses compact spacing around the byline and cover metadata. The render receipt records the verified opening, numbering map, and styled page count. Inspect the page rasters for figure legibility and browser-test the local images and navigation before delivery.

The source gate checks the Harbor fixture, all six canonical portfolio exports, and their figure presentations. The exact supplement PNGs in `manuscript/figures/` retain the package-generated bytes pinned by the replay receipts. A separate generator reads the checked JSON matrices and creates six print figures. The renderer copies the referenced presentation PNGs into `output/figures/` and retains the canonical originals in the consumed manuscript copy for byte verification. The information budget figure reports byte accounting and the collision figure reports an analytical bound. Keep both numerical illustrations separate from measured timing in the evidence appendix. [Harbor fixture](../examples/project/README.md) · [Figure sources and regeneration](figures/README.md)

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

## Generated manuscript sections

Every section that states a number is generated from a template. The prose of `manuscript/<section>.md` is `scripts/templates/<section>.md.in`, and `python scripts/generate_manuscript.py` fills it. A template names a value as `<<key>>` or `<<key|filter>>`. The modules in `scripts/manuscript_values/` compute each key from the tracked fixtures, receipts, package constants, schemas, and the audited claim ledger. The filters only format: words, thousands separators, digest prefixes, timestamps, and fixed decimals. A section's stipulated example choices, such as a hypothetical prior or the witness export it builds, are declared in `scripts/manuscript_values/inputs/<module>.json` with a description of what they stipulate. They are never measurements. Edit the template or the source, never the generated file.

`--check` regenerates every section in memory and compares it with the tracked file. It also scans the editable sources. Any digit left in a template, outside a value token and the named exceptions, fails the check. So does any number typed into a value module. The named exceptions are algorithm and standard names, record callsigns, citations, anchors, ordered-list markers, field, flag, and format names whose digits follow letters, percentile names, and a lone 0, 1, or 2 inside mathematics. `tests/test_manuscript_values.py` changes every leaf of every source a module reads, one at a time, and requires every value to move under at least one change. A value that no source can move was typed rather than derived. While drafting, `--only SECTION` writes one section and skips value modules that fail.

Number words are bound where a fixture change would falsify them, such as a count of records or columns. Structural and rhetorical words such as "two questions", "both columns", or "three orders of magnitude" remain prose.

## Generated lookup supplement

`manuscript/08_supplement_lookup.md` is generated. Its prose is `scripts/templates/08_supplement_lookup.md.in` and every measured number and table is filled from `experiments/lookup/evidence/measurements.json` by `python scripts/generate_lookup_evidence.py`. Its `{{name}}` tokens come from the receipt, the experiment's settings, and the search sizes that `tests/test_fast_admission.py` defines. Its `<<key>>` tokens come from the `spec` and `literature` value modules, as in the other sections. Edit the template, never the generated file. The generator stops if a comparison the prose states no longer holds in the receipt, and its `--check` mode fails when the section, the four lookup SVGs, or the research tables differ from the receipt. Captions say whether a figure is measured, analytic, or a proposed design.

## Binding test and benchmark evidence

Pass `--test-report build/evidence.json` to append a bounded JSON report. The report must be a strict JSON object with an exact `source_commit` field matching the source used for rendering. Duplicate JSON keys, invalid UTF-8, non-finite numbers, and reports above 64 KiB are refused. Include only public fixture/test results and non-secret environment metadata.

The producer records the supplied report's digest and includes its content as caller-supplied evidence. It does not run or certify the report's commands. No report means that the paper explicitly says measured execution evidence was not supplied; it does not invent test counts or benchmark results. A source commit alone does not establish that arbitrary reported metrics are correct, so the task's test receipts and review remain necessary.

## Outputs and review

The export tree contains `manuscript/` (consumed source copies and the evidence appendix), `output/pdf/callsigner_combined.pdf`, `output/web/index.html` and its local assets and section pages, `output/figures/`, the template composition report under `output/reports/`, optional `raster/` page images, and `render-receipt.json`. Raw TeX and compilation logs remain in the preserved ignored scratch project for diagnosis. Both successful and failed scratch projects are preserved for reviewed cleanup. The receipt binds:

- all tracked CallSigner source hashes and its clean source commit;
- the exact clean template commit and recorded origin identity;
- the rendered edition date, its source, and the exact staged manuscript hashes;
- the copied offline package closure identity, its verified web manifest, and the pinned package-lock digest;
- actual Python and native tool versions;
- the supplied test-report digest, when present;
- the SHA-256 and byte size of every exported regular file, including manuscript copies, the evidence appendix, composition reports, PDFs, complete local HTML assets, and optional rasters; the receipt itself is excluded to avoid a self-reference;
- page count and PDF text bounds.

The final artifact inventory rejects symlinks, escaping paths, and nonregular files anywhere in the export tree. Its coverage is the files exported at receipt creation time; files added by later reviewers are separate evidence and cannot borrow this producer's hashes.

The script rejects policy-relevant LaTeX log findings, missing or truncated PDF output, empty PDF pages, out-of-page text, inconsistent page counts, and remote or missing directly referenced HTML render assets. Inspect every raster for clipped text, overlap, unreadable table or code text, missing glyphs, and section transitions. Check that the handoff command and both pins are legible in print and that the matrix's status labels are readable without relying on color. The producer receipt leaves visual review pending. Retain the final PDF and HTML, producer receipt, source-bound gate receipt, and visual review results together.

`SOURCE_DATE_EPOCH` is set from the CallSigner source commit to reduce ambient time dependence. The recorded PDF and its layout are observations under the recorded TeX, fonts, Pandoc, and template versions.

Keep build output ignored and do not commit environments, raw logs, page rasters, or the scratch template project. Before retiring that worktree, account for its ignored asset copies and project directories through the vault's reviewed cleanup route. A private repository may retain a selected final PDF and compact receipt through an explicitly reviewed artifact path, but the default producer does not copy generated bytes into tracked source. No build publishes a release, deposits a manuscript, or changes repository visibility.

## Reproducible source archive

The wheel and source archive have a separate reproducible build check. Use the
selected release commit for both the manuscript and the distributions, and retain
each artifact's own verification record. [Distribution build procedure](testing.md#reproducible-distributions)
