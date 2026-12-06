"""Resource ceilings for untrusted inputs. Each cap is defined once, here.

Raw limits bound the bytes read from a caller-supplied file or string before
parsing. Canonical limits bound the normalized bytes whose SHA-256 is the
snapshot identifier. A snapshot must satisfy both: whitespace or key order can
make raw input larger than its canonical form, and neither bound implies the
other for arbitrary caller-built mappings.
"""

MAX_EPOCH = (1 << 32) - 1
"""Envelope epoch ceiling; the protocol's unsigned 32-bit field bound."""

MAX_CODE_CHARACTERS = 256
"""Code-point ceiling for one envelope text."""

MAX_CODE_UTF8_BYTES = 512
"""UTF-8 byte ceiling for one envelope text."""

MAX_REGISTRY_BYTES = 5 * 1024 * 1024
"""Raw and canonical byte ceiling for one registry snapshot."""

MAX_REGISTRY_ENTRIES = 100_000
"""Entry ceiling for one registry snapshot, independent of the byte ceiling."""

MAX_JSON_DEPTH = 16
"""Nesting ceiling for caller-built registry and project graph mappings."""

MAX_PROJECT_GRAPH_BYTES = 2 * 1024 * 1024
"""Raw and canonical byte ceiling for one project graph."""

MAX_PORTFOLIO_SPEC_BYTES = 64 * 1024
"""Raw byte ceiling for one portfolio export specification."""

MAX_PORTFOLIO_METADATA_BYTES = 4 * 1024 * 1024
"""Fits 192 typed cells with 256 relations and 160 Unicode title characters each."""

MAX_PORTFOLIO_PNG_BYTES = 2 * 1024 * 1024
"""Fits the 1972 × 1645 indexed image and encoding overhead at maximum layout size."""

MAX_PORTFOLIO_COLUMNS = 8
MAX_PORTFOLIO_ROWS = 24

MAX_TITLE_LENGTH = 42
"""Display ceiling for one portfolio title."""

MAX_ROW_LABEL_LENGTH = 20
"""Display ceiling for one portfolio row label."""

MAX_COLUMN_LABEL_LENGTH = 16
"""Display ceiling for one portfolio column label."""

SEED_BYTES = 32
"""Exact length of a namespace seed file."""
