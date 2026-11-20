# Manuscript heading callsigns

Each authored first-level heading in the CallSigner manuscript has its own
identity in this public fixture. The sections are document records contained by
the MANUSCRIPT project. Their short callsigns appear in the reading copy and in
the [heading index](heading-index.json), which also supplies every exact
envelope, source path, and rendered HTML fragment. The selected canonical
[registry](registry.json) and [graph](graph.json) contain 17 records, including
the project and all 16 authored sections.

Install CallSigner, then run from the checkout or unpacked source distribution.

~~~sh
python examples/heading-index/replay.py check
python examples/heading-index/replay.py resolve cs1:manuscript:1:b:c345a4qhxihgikggc9nug91gre:6tg0ra
~~~

The second command returns section INFO, UUID
`01a1f640-bc00-75a8-be4c-de2a61e25792`, and the location of the information
section in the manuscript. Supply a complete envelope to the resolver. The
callsign INFO is the display label returned after lookup. The published index
contains the envelopes for all sections and the project itself. Resolving the
project's envelope returns the list of section callsigns.

The portable HTML edition links to its local heading index below the contents.
The crosswalk provides the full codes, links to the existing section anchors,
and downloads of the JSON index and both pinned snapshots.

## Identities and reproducibility

The UUIDv7 fixture uses a fixed example timestamp and a domain-separated digest
of each source path. The public seed, namespace `manuscript`, and epoch `1` are
fixed. Changing a heading title or page number leaves that path identity and
its derived envelope unchanged. A changed title in the graph changes the
canonical graph digest. A renamed source path requires an explicit new identity
choice. The recorded evaluation instant selects a repeatable freshness result.

The three graphical plates and References retain their literal source headings
for the native template. The fixture enrolls all four and maps their envelopes
to the same anchors. The remaining first-level headings show the resolved short
callsign in parentheses. The template-generated execution evidence is outside
the set of authored sections.

To reproduce the three fixture files in a new directory, run:

~~~sh
mkdir -p build
python examples/heading-index/replay.py emit build/manuscript-heading-fixture
~~~

The fixture uses its published pins as expected values. Applications supply
independently trusted pins, select the registry and graph, and decide what a
resolved document identity permits.
