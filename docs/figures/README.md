# CallSigner manuscript figure sources

The SVGs are editable vector figures with titles and text alternatives. The manuscript uses local PNG editions so that the PDF and offline HTML consume the same images. The captions and surrounding prose give the detailed interpretation.

| Figure | Source and scope |
| --- | --- |
| Graphical abstract | The flow from one seeded value through three envelopes to a digest-selected registry and its typed project context. |
| Assurance paths | The implemented boundaries between keyed verification, snapshot lookup, and authentication. |
| Byte layout | The framing and length fields of the HMAC input. |
| Reversible surfaces | The canonical payload groupings and padding of the fixed 128-bit value. |
| Registry transitions | The same-epoch update rules and higher-epoch boundary. |
| Information budget | Exact UTF-8 lengths for namespace `harbor` and epoch `7`. Five separators, version, context, surface tag, and checksum contribute 22 bytes. The emoji payload length varies with the number of 3-byte anchor code points. |
| Ideal collision bound | The analytical union bound `n(n-1) / 2**129` for independent uniform raw 128-bit values. The points use `n = 7, 10000, 100000`. Both axes are logarithmic. |
| Project workflow | The seven synthetic records in `examples/project/graph.json`. The frame encodes the project's containment edges. The labeled arrows show the remaining typed relations. |
| Portfolio outcomes | Five selected snapshot pairs and the stage reached by each of the seven Harbor callsigns, with binding, graph, edge, and envelope counts. |
| Portfolio information | Exact outcome partitions and mutual information under a uniform seven-candidate model observing typed/miss flags only. |

The worked supplement has a separate generated PNG for each structured portfolio export. Run `python examples/supplement/replay.py --check` to verify the image bytes and corresponding metadata. Regenerate the supplement figures with `python examples/supplement/replay.py --emit NEW_DIRECTORY` and use each case directory’s `portfolio.png` for its manuscript figure. Preserve the corresponding JSON and rerun `--check` to compare the complete worked pair. [Supplement replay](../../examples/supplement/README.md) · [Package export profile](../portfolio-export.md)

Regenerate the two portfolio SVGs from the [frozen replay](../../examples/portfolios/results.json) with `python scripts/generate_portfolio_figures.py`. Regenerate diagram PNGs with librsvg from the repository root. The separately generated ImageGen cover is `manuscript/figures/cover.png` and is selected in the manuscript configuration.

```sh
for figure in docs/figures/*.svg; do
    filename=${figure##*/}
    rsvg-convert --zoom 2 --output "manuscript/figures/${filename%.svg}.png" "$figure"
done
```

The SVG-derived PNGs were produced with librsvg 2.63.4, Cairo 1.18.6, and Pango 1.58.2. Font availability and rasterizer versions can affect regenerated glyphs and bytes. Review the derivative and its caption after editing either edition. The manuscript build consumes the checked-in PNGs.
