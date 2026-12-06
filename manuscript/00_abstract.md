# Abstract `(ABSTRACT)` {#abstract}

CallSigner is a Python package and command-line tool that derives scoped record codes from UUIDv7 identities and resolves them offline against pinned project snapshots. A code carries the scoped value and a public transcription checksum; decoding establishes canonical syntax and the public checksum only. A registry checked against an expected SHA-256 digest maps the value back to a UUID and callsign, and a matching project graph adds the typed record and its outgoing links. A portfolio compares one ordered envelope set across several selected file pairs at a single instant and writes a byte-verifiable JSON and PNG export; standalone example projects and their replays ship with the package and its supplements.

The issuer uses a secret seed with HMAC-SHA-256 to derive a 128-bit value from a UUIDv7, namespace, and epoch.

We give collision and guessing bounds, derive the smallest set of records needed to keep the links from selected tasks, and measure what lookup results disclose. With a fixed scope and uniformly distributed admitted values, the byte length of an Emoji16 code reveals about 2.43 bits. In the measured workloads, decoding and loading the files each took longer than an exact dictionary lookup of an already decoded value.
