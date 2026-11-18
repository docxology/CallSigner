# Third-party references and licensing boundaries

CallSigner M0 implements published algorithms and uses separately installed Python dependencies. It does not vendor their implementations or third-party registry corpora. The initial draft's MPL-2.0 and CC-BY-4.0 choices remain proposed; this milestone does not claim licensing authority over upstream materials. Dependency metadata retains each dependency's own license.

The Bech32m checksum algorithm and primitive test vectors are described by Pieter Wuille in [BIP 350](https://github.com/bitcoin/bips/blob/master/bip-0350.mediawiki), licensed BSD-2-Clause. CallSigner's implementation is written for its custom envelope; its independent oracle is a second implementation, not a proof independent of the published algorithm. No Bitcoin address compatibility or BIP 350 error-detection guarantees are claimed for CallSigner envelopes.

The proquint tables follow Daniel Shawcross Wilkerson's [2009 description](https://arxiv.org/abs/0901.4016). The z-base-32 alphabet follows [Zooko O'Whielacronx's design](https://philzimmermann.com/docs/human-oriented-base-32-encoding.txt). Emoji16-v1 is an explicitly ordered list of Unicode characters, without bundled glyph artwork, CLDR annotations, or an imported emojilib corpus. Glyph rendering and accessibility differ by platform.

The methods manuscript cites primary publications and describes later TUF and recovery milestones as future work. It preserves attribution rather than importing their code or datasets.
