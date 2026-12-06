# Manuscript heading callsigns

The public fixture enrolls 18 main sections and 50 subsections as document
records in the MANUSCRIPT project. The HTML headings combine a callsign word,
a catalog number, and two emoji payload symbols. Subsections also show the
first four symbols of the z-base-32 payload. LEAK/whyt 08.04 🎈🌻 points to the
fourth subsection of INFO, item 08 in the authored catalog. The
[heading forms](heading-forms.json) bind those fields and all three complete
envelopes to the digest of the [heading index](heading-index.json). The index
supplies the UUID, source path, and stable HTML fragment for each label. It also
names the parent main section of each subsection. The selected
[registry](registry.json) and [graph](graph.json) contain 69 records, including
the project. Workshop, Archive, and Seed Library carry their own project
callsign prefixes and scopes in their [standalone supplements](../case_portfolios/README.md).

Install CallSigner, then run from the checkout or unpacked source distribution.

~~~sh
python examples/heading-index/replay.py check
python examples/heading-index/replay.py resolve cs1:manuscript:1:b:whytob9idbxp7fewzh57hohmay:zchqv7
~~~

The second command resolves LEAK to the subsection on disclosure from lookup
outcomes, with its exact UUID and HTML fragment. The registry and graph supply
the document identity and title. The index supplies the parent INFO and reading
location. Supply the complete envelope to the resolver. The HTML links below the cover let
you copy the same envelope or open the subsection. The full offline index
groups subsections under their main headings and offers all four fixture files.
There are 256 possible two-symbol previews and 59 distinct pairs in the checked
catalog. ABSTRACT and CITING both begin ⚓🔑. Use the whole envelope for resolution.

## Replay the same envelope across three views

Click any short callsign in the combined HTML manuscript to find its precise
envelope. The optional reading replay linked below the HTML cover and in the
heading index covers INFO, LEAK, and Harbor INSPECT. Choose z-base-32, voice
proquints, or emoji to see different renderings of the checked scoped value.

Run the package on the exact LEAK envelope, then emit the full three-query
comparison and its hashable PNG.

~~~sh
python examples/heading-index/reading_demo.py compare \
  cs1:manuscript:1:b:whytob9idbxp7fewzh57hohmay:zchqv7
python examples/heading-index/reading_demo.py check
mkdir -p build
python examples/heading-index/reading_demo.py emit build/reading-comparison
~~~

| View | Registry and graph | Result for LEAK |
| --- | --- | --- |
| Full | Full registry and full graph | Typed document plus heading location from the index |
| Main graph | Full registry and graph of main headings | Registry binding only |
| Main paired | Main headings in both files | Absent from registry |

INFO resolves in all three views. Harbor INSPECT is out of scope in all three.
The [canonical export](reading-portfolio.json) carries the results, pins, time,
and digest of the [exact PNG](reading-portfolio.png). The comparison command
accepts any canonical envelope. The browser replays just the published inputs.

## Identities and reproducibility

The UUIDv7 fixture uses a fixed example timestamp. Main section identities use
a domain-separated digest of the source path, and subsection identities use the
source path and stable heading anchor with their own domain. The public seed,
namespace `manuscript`, and epoch `1` are fixed. A title or page number change
can retain the identifier and envelope. A different title changes the
canonical graph digest. The template-generated execution appendix sits
outside the authored heading inventory.

Reproduce the four fixture files in a new directory.

~~~sh
mkdir -p build
python examples/heading-index/replay.py emit build/manuscript-heading-fixture
~~~

The fixture uses its published pins as expected values. Applications supply
independently trusted pins, select the registry and graph, and decide what a
resolved document identity permits. [Manuscript guide](../../docs/manuscript/README.md)
