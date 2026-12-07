# CallSigner manuscript figure sources

The 28 editable SVG figures share navy text, teal for evidence and lookup steps, and muted rules for comparing rows and panels. Burgundy marks selected misses or analytical bounds. Read the direct labels, shapes, and line patterns to distinguish results in grayscale. The same labeled PNGs appear in the PDF and offline HTML. Each SVG has a title and description, and the manuscript captions explain how to interpret the figures.

| Figure | Source and scope |
| --- | --- |
| Cover | The Python library and CLI overview shows code derivation, the envelope, and the inputs and results of each lookup and verification step. The lower panel presents the public conformance specimen: one 128-bit value rendered in the proquint, z-base-32, and emoji16 surfaces, with the checksum assurance footnote. |
| Graphical abstract | Four stages from a seeded UUID to a typed record: issue, decode, expand, and resolve, traced with the public conformance specimen. The footer states what decoding and snapshot membership establish and what they leave open. |
| Offline handoff | A generic `callsigner project resolve` recipe: the recipient command with placeholders, the anatomy of the registry snapshot and project graph files, the trust rules for the expected canonical digests, and the result shapes. |
| Portfolio comparison | An illustrative status-taxonomy grid, not measured data: placeholder codes across five selected pairs, colored by the outcome stage reached, with the legend and notes on the shared instant and export metadata. |
| Field copy | The smaller files keep the Harbor project, inspection task, checklist, and team, with four records and four registry entries. The full files still contain all seven. |
| Harbor worked example | The guide quotes a sentence from the checklist. Both exact document references, section headings, and revision hashes appear beside the quotation. |
| Assurance paths | The implemented boundaries between keyed verification, snapshot lookup, and authentication. |
| Byte layout | The framing and length fields of the HMAC input. |
| Reversible surfaces | The canonical payload groupings and padding of the fixed 128-bit value. An outline identifies the first Proquint word and the padding has its own label. |
| Registry transitions | The same-epoch update rules and higher-epoch boundary. |
| Information budget | Exact UTF-8 lengths for a six-byte namespace and a one-digit epoch. Five separators, version, context, surface tag, and checksum contribute 22 bytes. The emoji payload length varies with the number of 3-byte anchor code points. |
| Ideal collision bound | The analytical union bound `n(n-1) / 2**129` for independent uniform raw 128-bit values. The points use `n = 7, 10000, 100000`. Both axes are logarithmic. |
| Project workflow | The seven synthetic records in `examples/project/graph.json`, with directed containment and labeled relations. The lower strip shows registry lookup by value and the subsequent graph join by UUID. |
| Portfolio outcomes | Five selected snapshot pairs and the stage reached by each of the seven Harbor callsigns. Switching from graph-only to paired packaging within Field or Review changes their registry-only outcomes to absences while retaining their typed roster. |
| Portfolio information | Exact flag partitions, mutual information, and average best one-guess success under a uniform seven-candidate model. |
| Prior-sensitive disclosure | Exact one-guess probabilities and Shannon information for the same Harbor hit/miss classes under two specified priors. |
| Supplement audit | The 31 outcomes tabulated from the three released JSON matrices, with paired full-receipt digest prefixes. |
| Lookup phases | Thirteen median timing observations on a shared logarithmic axis, grouped by where each step occurs in lookup. |
| Lookup residuals | Four populations on matched log–log panels show maximum absolute rank error, with a square-root reference for uniform values. |
| Lookup tradeoff | Paired panels report bytes per key and measured p99 lookup time at two sizes. Dictionary sizes are resident bytes and compact structure sizes are serialized bytes. Each metric uses a shared scale across the two sizes. |
| Lookup authority | The experimental design: the validated registry is the only authority, an optional sidecar may narrow the search, and the exact path is the fallback. |
| Harbor citation audit | An installed fixture binds a PUBLISH dependency check, two exact text revisions, and a quoted sentence at the selected anchors. |

The six supplement presentation figures show the checked JSON outcomes with direct labels and the canonical PNG digest prefix. Each SVG describes the selected columns, their typed row counts, and the result of every cell, including the kind of each typed record. The `supplement-*.png` replay artifacts retain their original bytes and digests. The labeled `supplement-*-presentation.png` figures are rasterized from separate SVGs. The generator verifies the canonical PNG and JSON bytes against each fixture receipt. Its `--check` mode verifies the deterministic SVG and its recorded presentation PNG digest without invoking a rasterizer. Regenerate the SVGs and presentation PNGs with `python scripts/generate_supplement_presentations.py`. Use `--rasterizer` to pass the pinned `rsvg-convert` executable. [Supplement replay](../../examples/supplement/README.md) · [Standalone replays](../../examples/case_portfolios/README.md)

Regenerate the five evidence SVGs with `python scripts/generate_portfolio_figures.py`. Their inputs are the [portfolio replay](../../examples/portfolios/results.json), the [supplement receipt](../../examples/supplement/receipt.json) and exported JSON, and the [Harbor citation sidecar](../../examples/project/citation-evidence.json). Run `python scripts/generate_cover.py` to regenerate the cover: the cover and abstract plates are built from the tracked conformance vectors in `vectors/codec-v1.json`, the handoff and verification plates are static generic content, and the case plate is rebuilt from the Harbor fixtures only. Run `python scripts/generate_field_copy_figure.py` to regenerate the Field copy from the Harbor codes, graph, and portfolio replay. Use `--check` to compare with the checked-in SVGs. The manuscript opens with the cover, lookup, handoff, and file comparison on PDF pages 1–4. The Field copy appears with the file selection method, and the citation plate appears with the Harbor worked case. Regenerate diagram PNGs with librsvg from the repository root.

```sh
export PANGOCAIRO_BACKEND=fc  # resolve the DejaVu fonts through fontconfig
for figure in docs/figures/*.svg; do
    filename=${figure##*/}
    case "$filename" in *-presentation.svg) continue ;; esac
    rsvg-convert --zoom 2 --output "manuscript/figures/${filename%.svg}.png" "$figure"
done
```

The SVGs request DejaVu Sans, DejaVu Sans Mono, and DejaVu Serif, and their layouts fit those fonts' metrics. Rasterize them with the DejaVu fonts installed. Homebrew's `rsvg-convert` on macOS needs `PANGOCAIRO_BACKEND=fc`; without it, Pango selects fonts through Core Text and substitutes a system font. The cover and the abstract, handoff, verification, and case plates use `rsvg-convert` 2.63.4, Cairo 1.18.6, Pango 1.59.0, and DejaVu 2.35, and regenerate byte for byte with that toolchain. The other manuscript figure PNGs, including the four lookup figures, use `rsvg-convert` 2.60.0, Cairo 1.18.4, Pango 1.56.3, and DejaVu 2.37; the newer toolchain reproduces them to anti-aliasing. Font and rasterizer versions affect glyphs and bytes, so review each derivative and its caption at its printed size. The manuscript build consumes the checked-in PNGs.

Regenerate the four lookup SVGs with `python scripts/generate_lookup_evidence.py`. Their input is `experiments/lookup/evidence/measurements.json`, and `--check` compares them with the receipt.
