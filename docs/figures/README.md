# CallSigner manuscript figure sources

The SVGs are editable vector figures with titles and text alternatives. They use black, white, and gray with red for emphasis. The manuscript uses local PNG editions so that the PDF and offline HTML consume the same images. The captions and surrounding prose give the detailed interpretation.

| Figure | Source and scope |
| --- | --- |
| Cover | The general issuance, transmission, lookup, and export workflow. The Harbor fixture supplies typed record references, a citation, and three outcomes for the same INSPECT envelope. Workshop and Archive add coverage and citation results for independent projects. |
| Graphical abstract | An annotated LEAK envelope, the path from the scoped value to its document record, and a comparison of complete envelope byte lengths. |
| Harbor worked example | A directed diagram of the fictional project’s task, document, and team relationships, with the exact envelopes and revision digests for the guide citation. |
| Portfolio comparison and export | The package-generated comparison of INFO, LEAK, and Harbor INSPECT across three manuscript views. The highlighted LEAK row shows how the outcome changes with the pinned files. The plate also gives the exact exported PNG digest and results from two standalone project examples. |
| Assurance paths | The implemented boundaries between keyed verification, snapshot lookup, and authentication. |
| Byte layout | The framing and length fields of the HMAC input. |
| Reversible surfaces | The canonical payload groupings and padding of the fixed 128-bit value. |
| Registry transitions | The same-epoch update rules and higher-epoch boundary. |
| Information budget | Exact UTF-8 lengths for namespace `harbor` and epoch `7`. Five separators, version, context, surface tag, and checksum contribute 22 bytes. The emoji payload length varies with the number of 3-byte anchor code points. |
| Ideal collision bound | The analytical union bound `n(n-1) / 2**129` for independent uniform raw 128-bit values. The points use `n = 7, 10000, 100000`. Both axes are logarithmic. |
| Project workflow | The seven synthetic records in `examples/project/graph.json`. The frame encodes the project's containment edges. The labeled arrows show the remaining typed relations. |
| Portfolio outcomes | Five selected snapshot pairs and the stage reached by each of the seven Harbor callsigns, with binding, graph, edge, and envelope counts. |
| Portfolio information | Exact flag partitions, mutual information, and average best one-guess success under a uniform seven-candidate model. |
| Prior-sensitive disclosure | Exact one-guess probabilities and Shannon information for the same Harbor hit/miss classes under two specified priors. |
| Supplement audit | The 31 outcomes tabulated from the three released JSON matrices, with paired full-receipt digest prefixes. |
| Lookup phases | Measured median time of each step from envelope to result, on a logarithmic axis, from the lookup receipt. |
| Lookup residuals | Measured largest rank error of a uniform predictor for four key populations, with the theoretical square-root expectation for uniform values. |
| Lookup tradeoff | Measured serialized bytes per key against p99 lookup time for each exact structure at two sizes. |
| Lookup authority | The experimental design: the validated registry is the only authority, an optional sidecar may narrow the search, and the exact path is the fallback. |
| Harbor citation audit | An installed fixture binds a PUBLISH dependency check, two exact text revisions, and a quoted sentence at the selected anchors. |

The supplements have a separate generated PNG for each structured portfolio export. The [standalone case replays](../../examples/case_portfolios/README.md) verify the Workshop and Archive PNGs, their JSON exports, and document citation receipts. The manuscript uses grayscale presentation copies. The canonical PNGs in `manuscript/figures/` retain the exact bytes for digest checks. Run `python examples/supplement/replay.py --check` to verify the image bytes and corresponding metadata. Regenerate the supplement figures with `python examples/supplement/replay.py --emit NEW_DIRECTORY` and use each case directory’s `portfolio.png` for its manuscript figure. Preserve the corresponding JSON and rerun `--check` to compare the complete worked pair. [Supplement replay](../../examples/supplement/README.md) · [Package export profile](../portfolio-export.md)

Regenerate the five evidence SVGs with `python scripts/generate_portfolio_figures.py`. Their inputs are the [portfolio replay](../../examples/portfolios/results.json), the [supplement receipt](../../examples/supplement/receipt.json) and exported JSON, and the [Harbor citation sidecar](../../examples/project/citation-evidence.json). Regenerate diagram PNGs with librsvg from the repository root. Run `python scripts/generate_cover.py` to regenerate all four opening SVGs from the checked heading, Harbor, reading comparison, and standalone case fixtures. Use `--check` to compare them with the checked-in sources. The cover PNG is selected in the manuscript configuration. The next three plates occupy PDF pages 2 through 4 in the same order as the manuscript frontmatter.

```sh
for figure in docs/figures/*.svg; do
    filename=${figure##*/}
    rsvg-convert --zoom 2 --output "manuscript/figures/${filename%.svg}.png" "$figure"
done
```

The three graphical plate PNGs use librsvg 2.60.0, Cairo 1.18.4, Pango 1.56.3, and DejaVu fonts. The other SVG-derived PNGs use librsvg 2.63.4, Cairo 1.18.6, and Pango 1.58.2. Font availability and rasterizer versions can affect regenerated glyphs and bytes. Review the derivative and its caption after editing either edition. The manuscript build consumes the checked-in PNGs.

Regenerate the four lookup SVGs with `python scripts/generate_lookup_evidence.py`. Their input is `experiments/lookup/evidence/measurements.json`, and `--check` compares them with the receipt.
