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

The example portfolio PNG profile uses bitmap glyphs defined in
`src/callsigner/_portfolio_png.py`. The figure SVG files reference system fonts
including [DejaVu Sans and DejaVu Sans Mono](https://dejavu-fonts.github.io/License.html).
The Python distributions contain no font files. A separate manuscript render
uses its own template, fonts, and local MathJax packages. See the
[manuscript build guide](docs/manuscript-build.md) for those inputs.
