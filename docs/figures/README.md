# CallSigner manuscript figure sources

The SVGs are editable vector figures with titles and text alternatives. The manuscript uses local PNG editions so that the PDF and offline HTML consume the same images. The captions and surrounding prose give the detailed interpretation.

| Figure | Source and scope |
| --- | --- |
| Cover | The journey from a framed input to a typed project record. The Harbor roster gives the exact number of project, task, document, and entity records. The citation occurs in the application. |
| Graphical abstract | The common issuance and decoding path, then the seed-holder and selected-reader paths with their different inputs and claims. |
| Harbor at a glance | The checked seven-record Harbor graph and an illustrative citation occurrence with explicit source and target document anchors. |
| Verification and portable evidence | Five verification questions at the codec, registry, and application boundaries, followed by the exact PNG digest in the JSON sidecar. |
| Assurance paths | The implemented boundaries between keyed verification, snapshot lookup, and authentication. |
| Byte layout | The framing and length fields of the HMAC input. |
| Reversible surfaces | The canonical payload groupings and padding of the fixed 128-bit value. |
| Registry transitions | The same-epoch update rules and higher-epoch boundary. |
| Information budget | Exact UTF-8 lengths for namespace `harbor` and epoch `7`. Five separators, version, context, surface tag, and checksum contribute 22 bytes. The emoji payload length varies with the number of 3-byte anchor code points. |
| Ideal collision bound | The analytical union bound `n(n-1) / 2**129` for independent uniform raw 128-bit values. The points use `n = 7, 10000, 100000`. Both axes are logarithmic. |
| Project workflow | The seven synthetic records in `examples/project/graph.json`. The frame encodes the project's containment edges. The labeled arrows show the remaining typed relations. |
| Portfolio outcomes | Five selected snapshot pairs and the stage reached by each of the seven Harbor callsigns, with binding, graph, edge, and envelope counts. |
| Portfolio information | Exact flag partitions, mutual information, and average best one-guess success under a uniform seven-candidate model. |
| Supplement audit | The 31 outcomes tabulated from the three released JSON matrices, with paired full-receipt digest prefixes. |
| Harbor citation audit | An installed fixture binds a PUBLISH dependency check, two exact text revisions, and a quoted sentence at the selected anchors. |

The worked supplement has a separate generated PNG for each structured portfolio export. Run `python examples/supplement/replay.py --check` to verify the image bytes and corresponding metadata. Regenerate the supplement figures with `python examples/supplement/replay.py --emit NEW_DIRECTORY` and use each case directory’s `portfolio.png` for its manuscript figure. Preserve the corresponding JSON and rerun `--check` to compare the complete worked pair. [Supplement replay](../../examples/supplement/README.md) · [Package export profile](../portfolio-export.md)

Regenerate the four evidence SVGs with `python scripts/generate_portfolio_figures.py`. Their inputs are the [portfolio replay](../../examples/portfolios/results.json), the [supplement receipt](../../examples/supplement/receipt.json) and exported JSON, and the [Harbor citation sidecar](../../examples/project/citation-evidence.json). Regenerate diagram PNGs with librsvg from the repository root. The cover has the editable source `cover.svg`. Its PNG is selected in the manuscript configuration. The next three plates occupy PDF pages 2 through 4 in the same order as the manuscript frontmatter.

```sh
for figure in docs/figures/*.svg; do
    filename=${figure##*/}
    rsvg-convert --zoom 2 --output "manuscript/figures/${filename%.svg}.png" "$figure"
done
```

The SVG-derived PNGs were produced with librsvg 2.63.4, Cairo 1.18.6, and Pango 1.58.2. Font availability and rasterizer versions can affect regenerated glyphs and bytes. Review the derivative and its caption after editing either edition. The manuscript build consumes the checked-in PNGs.
