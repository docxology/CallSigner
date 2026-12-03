# Abstract `(ABSTRACT)` {#abstract}

In the fictional Harbor survey, the Field team inspects a boat landing, a place on the shore where people board and leave boats. A field note carries a CallSigner code. With the Harbor project files on a laptop, a teammate can look up the task and follow its links to the Field checklist and the assigned team. Those records still work in a smaller Field copy. A second code returns the publication task, just its ID and callsign, or no match, depending on which files the reader has.

CallSigner is a Python package and command-line tool. The issuer uses a secret seed with HMAC-SHA-256 to derive a 128-bit value from a UUIDv7, namespace, and epoch. The code carries that value and a public checksum. A registry checked against an expected SHA-256 digest maps the value back to the UUID and callsign. Its matching project graph supplies the title and links. Both lookups run offline.

We give collision and guessing bounds, derive the smallest set of records needed to keep the links from selected tasks, and measure what lookup results disclose. With a fixed scope and uniformly distributed admitted values, the byte length of an Emoji16 code reveals about 2.43 bits. In the measured workloads, decoding and loading the files each took longer than an exact dictionary lookup of an already decoded value.
