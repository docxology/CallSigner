# Third-party references and licensing boundaries

CallSigner implements published algorithms and relies on separately installed Python dependencies. The respective dependency projects publish their licensing terms. Third-party specifications and publications are cited at their sources.

The Bech32m checksum algorithm and primitive test vectors are described by Pieter Wuille in [BIP 350](https://github.com/bitcoin/bips/blob/master/bip-0350.mediawiki), licensed BSD-2-Clause. CallSigner's implementation is written for its custom envelope; its independent oracle is a second implementation, not a proof independent of the published algorithm. No Bitcoin address compatibility or BIP 350 error-detection guarantees are claimed for CallSigner envelopes.

The proquint tables follow Daniel Shawcross Wilkerson's [2009 description](https://arxiv.org/abs/0901.4016). The z-base-32 alphabet follows [Zooko O'Whielacronx's design](https://philzimmermann.com/docs/human-oriented-base-32-encoding.txt). Emoji16-v1 is an explicitly ordered list of Unicode characters, without bundled glyph artwork, CLDR annotations, or an imported emojilib corpus. Glyph rendering and accessibility differ by platform.

The wheel includes this notice and the runtime's Python modules and schemas.
The runtime dependency [jsonschema](https://github.com/python-jsonschema/jsonschema)
and its dependencies are installed separately. The source distribution adds
the test that cites the BIP 350 primitive checksum vector, the standalone
generator, and the experimental implementations. It also carries worked
examples, manuscript figure sources and raster output, and the local
reading-demo script.

## Repository-authored assets

The source audit matched all 34 files in `manuscript/figures/` to the
following local sources. Each name in the table has a `.png` extension.

| Origin | Manuscript figures |
| --- | --- |
| `scripts/generate_cover.py`, using tracked codec vectors and Harbor case fixtures | `cover`, `graphical-abstract`, `graphical-handoff`, `graphical-case`, `graphical-verification` |
| `scripts/generate_portfolio_figures.py`, using tracked replay results and citation evidence | `citation-audit`, `portfolio-information`, `portfolio-views`, `prior-disclosure`, `supplement-audit` |
| `scripts/generate_lookup_evidence.py`, using tracked lookup evidence and the lookup design | `lookup-authority`, `lookup-phases`, `lookup-residuals`, `lookup-tradeoff` |
| Editable diagrams authored in `docs/figures/` | `assurance-paths`, `ideal-collision-bound`, `information-budget`, `message-bytes`, `project-workflow`, `registry-transitions`, `surface-bits` |
| `scripts/generate_supplement_presentations.py`, using checked portfolio exports | `supplement-archive-presentation`, `supplement-closure-presentation`, `supplement-composition-presentation`, `supplement-packaging-presentation`, `supplement-seedbank-presentation`, `supplement-workshop-presentation` |
| `scripts/generate_field_copy_figure.py`, using tracked Harbor and portfolio replay fixtures | `graphical-field-copy` |
| Exact exports from `examples/supplement/replay.py` and `examples/case_portfolios/replay.py` | `supplement-archive`, `supplement-closure`, `supplement-composition`, `supplement-packaging`, `supplement-seedbank`, `supplement-workshop` |

The first 28 PNGs in this inventory have same-named editable SVG sources
in `docs/figures/`. Those SVGs use drawing primitives, text, and internal
references. The six exact supplement PNGs and
`examples/heading-index/reading-portfolio.png` use the repository's
indexed PNG encoder and fixed 5-by-7 bitmap glyphs in
`src/callsigner/_portfolio_png.py`. The replay checks verify those exact
PNG bytes or their pinned digests.

The worked examples cover the standalone registry, the fictional Harbor
documents and project, Harbor portfolio projections, the manuscript's
heading index and reading replay, the Closure, Composition, and Packaging
supplements, and the synthetic Archive, Seed Library, and Workshop cases.
Their data and export inputs come from the tracked fixtures. The reading
page uses repository-authored HTML and CSS in `scripts/reading_demo_page.py`,
the local `scripts/reading-demo.js` driver using browser APIs, and the
tracked heading fixtures and exports. The audited CallSigner sources
contain no embedded third-party imagery, vendored browser library, or
unattributed third-party non-font visual, web, or example asset.

## Fonts and rendered editions

The figure SVGs refer to system fonts, primarily
[DejaVu Sans, DejaVu Sans Mono, and DejaVu Serif](https://dejavu-fonts.github.io/License.html),
with system fallbacks. Rasterized figure lettering uses the rasterizer's
installed fonts. The Python distributions contain no font files. Rendered
PDF and HTML editions use the separately pinned `docxology/template`
toolchain and its rendering inputs.

The offline HTML carries MathJax 4.0.0 and the MathJax New Computer Modern
font package 4.0.0. Both package manifests declare Apache-2.0, and the
MathJax export includes its license text. The exported New Computer Modern
WOFF2 fonts also carry copyright and license notices in their OpenType name
tables. They identify Antonis Tsolomitis and the GUST Font License. Preserve
those notices and the applicable font license when distributing the web
edition. [Pinned MathJax NewCM metadata](https://registry.npmjs.org/@mathjax%2Fmathjax-newcm-font/4.0.0) ·
[GUST Font License](https://tug.org/fonts/licenses/GUST-FONT-LICENSE.txt) ·
[New Computer Modern on CTAN](https://ctan.org/pkg/newcomputermodern)

The template's bundled web font loader includes Liberation fonts and
LZMA-JS. Their SIL Open Font License and MIT notices are included in the
loader. The [manuscript build guide](docs/manuscript-build.md) describes
the pinned inputs and the export verification boundary.

First-party CallSigner code and documentation are available under the
[MIT License](LICENSE). Third-party materials retain their own terms.
