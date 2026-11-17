# CallSigner manuscript figure sources

The four SVGs are editable, original vector diagrams. They describe the reference algorithm and local assurance policy. Each contains a title and description. The manuscript supplies the full caption and surrounding explanation.

The manuscript uses PNG editions so PDF and offline HTML consume the same images. Each image has a 1,920 px native width. From the repository root, regenerate the PNGs using librsvg:

```sh
for figure in docs/figures/*.svg; do
    filename=${figure##*/}
    rsvg-convert --zoom 2 --output "manuscript/figures/${filename%.svg}.png" "$figure"
done
```

The supplied PNGs were produced with librsvg 2.63.4, Cairo 1.18.6, and Pango 1.58.2. Font availability and rasterizer versions can affect regenerated glyphs and bytes. Review the rendered diagram and caption after editing either edition. The manuscript build consumes the checked-in PNGs and does not require the SVG rasterizer.
