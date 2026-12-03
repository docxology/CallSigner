# CallSigner manuscript figure sources

The SVGs are editable vector figures with titles and text alternatives. Most technical figures use grayscale with red for emphasis. The cover uses navy and ivory, the issuer and reader diagram uses teal, the comparison matrix uses cobalt, and the Harbor citation ledger uses ochre. Direct labels, arrows, and rules preserve their reading order and comparisons in grayscale. The manuscript uses local PNG editions for identical artwork in the PDF and offline HTML. Captions provide text alternatives, and the surrounding prose gives the detailed interpretation.

| Figure | Source and scope |
| --- | --- |
| Cover | A code-to-heading specimen leads into the three offline lookup stages and the application's responsibility for trust. The example comes from the checked LEAK heading fixture. |
| Graphical abstract | The envelope connects the issuer's derivation and the reader's lookup stages. The keyed derivation verdict and application identity checks have their own labels. |
| Portfolio comparison and export | A ruled table links each lookup outcome to the data it returns. A checked LEAK row compares three file selections, followed by verification of the JSON and PNG pair. |
| Harbor worked example | A pinned INSPECT lookup shows the selected task and its directed links. A pull quote and document ledger locate the exact cited text and identify both revisions. |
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

The six supplement presentation figures show the checked JSON outcomes with direct labels and the canonical PNG digest prefix. Each SVG describes the selected columns, their typed row counts, and the result of every cell, including the kind of each typed record. The exact `supplement-*.png` replay artifacts retain their original bytes and digests. The labeled `supplement-*-presentation.png` figures are rasterized from separate SVGs. The generator verifies the canonical PNG and JSON bytes against each fixture receipt. Its `--check` mode verifies the deterministic SVG and its recorded presentation PNG digest without invoking a rasterizer. To regenerate the two presentation files together, run `python scripts/generate_supplement_presentations.py` with librsvg and DejaVu fonts available. Use `--rasterizer` to pass an explicit `rsvg-convert` executable. [Supplement replay](../../examples/supplement/README.md) · [Standalone replays](../../examples/case_portfolios/README.md)

Regenerate the five evidence SVGs with `python scripts/generate_portfolio_figures.py`. Their inputs are the [portfolio replay](../../examples/portfolios/results.json), the [supplement receipt](../../examples/supplement/receipt.json) and exported JSON, and the [Harbor citation sidecar](../../examples/project/citation-evidence.json). Regenerate diagram PNGs with librsvg from the repository root. Run `python scripts/generate_cover.py` to regenerate the cover and three plates. The worked illustrations use checked heading, reading comparison, and Harbor fixtures. Use `--check` to compare with the checked-in SVGs. The manuscript opens with the cover and two capability plates on PDF pages 1–3. The Harbor plate appears with its worked case.

```sh
for figure in docs/figures/*.svg; do
    filename=${figure##*/}
    case "$filename" in *-presentation.svg|lookup-*.svg) continue ;; esac
    rsvg-convert --zoom 2 --output "manuscript/figures/${filename%.svg}.png" "$figure"
done
```

The main manuscript figure PNGs use `rsvg-convert` 2.60.0, Cairo 1.18.4, Pango 1.56.3, and DejaVu 2.37. The four lookup PNGs for the 1.0.0 edition use librsvg 2.54.7, Cairo 1.16.0, Pango 1.50.12, and DejaVu 2.37. Regenerate them separately in that environment after an intentional update to their measured SVG sources. Font availability and rasterizer versions can affect regenerated glyphs and bytes. Review the derivative and its caption after editing either edition. The manuscript build consumes the checked-in PNGs.

Regenerate the four lookup SVGs with `python scripts/generate_lookup_evidence.py`. Their input is `experiments/lookup/evidence/measurements.json`, and `--check` compares them with the receipt.
