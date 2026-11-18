# Structured portfolio export

A portfolio export evaluates one ordered list of envelopes against an ordered list of selected snapshot pairs. It writes canonical JSON with full structured results and a multi-column PNG suitable for inspection and exact byte hashing. Every column uses its own registry and graph pins. Input and output can stay local. [Worked exports](../examples/supplement/README.md)

## Specification

Run `callsigner portfolio export SPEC.json --output-dir NEW_DIRECTORY`. Choose an existing parent for the new output directory. The UTF-8 specification can occupy up to 64 KiB. The parser accepts the documented fields and rejects duplicate keys. The specification has exactly these top-level fields.

| Field | Meaning |
| --- | --- |
| `format` | Literal `callsigner-portfolio-export-input-v1`. |
| `title` | Title shown above the grid, at most 42 characters. |
| `at` | Required canonical UTC instant in the form `YYYY-MM-DDTHH:MM:SSZ`. Every selected registry must be fresh at this instant. |
| `columns` | One to eight objects in display order. Each supplies `label`, `registry`, `registry_sha256`, `graph`, and `graph_sha256`. File paths are absolute or relative to the parent of the supplied specification path. |
| `rows` | One to 24 objects in display order. Each supplies `label` and a complete canonical `code` envelope. |

All specification fields within a column or row are strings. Use nonempty snapshot paths. A column label can have up to 16 characters and a row label up to 20. Labels are distinct within the corresponding axis. The display profile supports uppercase ASCII letters, digits, spaces, and the punctuation `-_.:/()+`. The title follows the same alphabet. Use at least one character and omit surrounding space in the title and all labels. Labels describe the operator's selection. Resolved callsigns come from the selected registry and can differ between columns.

Each registry and graph digest is 64 lowercase hexadecimal characters. The CLI checks the corresponding canonical content, checks that each graph identifies its selected registry, and applies the same freshness time to every column. It validates the exact canonical spelling and checksum of every envelope even if all columns are out of scope. Keep source pins independent of the files whose authority matters. [Registry contract](registry-format.md) · [Graph contract](project-graph.md) · [Command reference](cli.md)

For example, this specification selects one lookup against the full Harbor view when saved alongside the public Harbor snapshot files. The worked exports show how to produce multi-column specifications with independent snapshots.

~~~json
{
  "format": "callsigner-portfolio-export-input-v1",
  "title": "HARBOR CHECK",
  "at": "2026-11-17T12:00:00Z",
  "columns": [
    {
      "label": "FULL",
      "registry": "registry.json",
      "registry_sha256": "7c9652fef694837b202245fd4af084580d243ed708bd104ecc0ed437f764578b",
      "graph": "graph.json",
      "graph_sha256": "3e9577aa550a7f2bd3651f183c59b5baf30d8c1d78e1acc8b2722341c49a2756"
    }
  ],
  "rows": [
    {"label": "HARBOR", "code": "cs1:harbor:7:b:trbp43qh6amskji5s6nqb6zwph:a55hh2"}
  ]
}
~~~

## Cell semantics

Read each cell independently. The resolver tests scope, local binding, and typed context in this order.

| `status` | Observed result | Identity fields |
| --- | --- | --- |
| `out-of-scope` | The valid envelope names a different namespace or epoch from the column. | Status only. |
| `absent` | Scope matches and the registry has no binding for its decoded value. | Status only. |
| `registry-only` | The registry contains the binding and the selected graph omits that UUID. | `callsign` and `canonical_id`. |
| `typed` | Registry and graph both resolve. | `callsign`, `canonical_id`, `kind`, `title`, and `relations`. |

Absent, out-of-scope and registry-only cells are valid export results. A malformed envelope, invalid file, stale snapshot, wrong pin, or invalid specification fails the command. Export status describes the selected columns at one evaluation instant. Another selected registry, graph, or catalogue may return different data.

## Output pair

| File | Contract |
| --- | --- |
| `portfolio.json` | Compact UTF-8 with sorted object keys and no final newline. The root has `format` with value `callsigner-portfolio-export-v1`, `title`, `at`, `columns`, `rows`, and `png`. |
| `portfolio.png` | Deterministic raster of the ordered selection. The `callsigner-indexed-png-v1` profile uses bundled bitmap glyphs, a fixed 4-bit indexed color palette, and explicit PNG encoding. The same profile and layout inputs produce byte-identical results using Python alone. |

`columns` preserves input order. An entry has `label`, `namespace`, `epoch`, `registry_version`, `registry_sha256`, and `graph_sha256`. `rows` preserves input order, with `label`, original `code`, envelope `namespace`, `epoch`, `surface`, and `cells`. Cells are in column order. Typed cell relations contain `relation` and `target` UUID. The `png` object gives `profile`, `width`, `height`, and `sha256` of the exact PNG file. The grid shows the evaluation time, input labels and scopes, row surface, and lookup stage. A typed cell also shows the actual callsign and kind, and a registry-only cell shows the actual callsign. Long callsigns appear in up to two lines. The JSON preserves the complete UUIDs, titles, and typed relations.

The CLI creates a new directory with owner-only permissions and publishes the JSON last as a completion marker. Verify the pair using that marker and both expected hashes before treating an interrupted export as complete. On success, stdout returns `metadata_sha256`, `png_sha256`, `width`, `height`, `rows`, and `columns`. The first digest hashes the exact JSON bytes. The second hashes the exact PNG bytes.

Verify the **file bytes** with `hashlib.sha256(path.read_bytes()).hexdigest()`. Compare the two file digests with trusted expected values when available, then compare `portfolio.json`'s `png.sha256` with the PNG digest. A viewer or image editor can re-encode the same-looking pixels with a different file digest. Use the original artifact bytes for verification. Different metadata can give identical visible grid content. The PNG digest identifies the visual output, and the separate metadata digest identifies the selected digests, envelopes, and full typed records. Keep the files together for structured fields, provenance, and accessible alternatives to reading the grid.

The digest binds one representation of selected results. The surrounding application assigns authority to the source pins and decides who can receive the exported records. PNG and JSON may reveal public callsigns, selected identities, relationship metadata, status patterns, and locally selected scope. A shared status can remain informative across views even when it omits a UUID.

## Python entry point

~~~python
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

from callsigner.portfolio import ExportColumn, ExportRow, build_export
from callsigner.project import ProjectGraph
from callsigner.registry import Registry

fixture = Path("examples/project")
selection = json.loads((fixture / "codes.json").read_bytes())
registry = Registry.from_json(
    (fixture / "registry.json").read_bytes(),
    expected_sha256=selection["registry_sha256"],
)
graph = ProjectGraph.from_json(
    (fixture / "graph.json").read_bytes(),
    registry=registry,
    expected_sha256=selection["graph_sha256"],
)
at = datetime.strptime(selection["at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
artifact = build_export(
    title="HARBOR CHECK",
    at=at,
    columns=[ExportColumn("FULL", registry, graph)],
    rows=[ExportRow("HARBOR", selection["codes"]["HARBOR"]["surfaces"]["b"])],
)
metadata = json.loads(artifact.metadata)
assert metadata["rows"][0]["cells"][0]["callsign"] == "HARBOR"
assert metadata["png"]["sha256"] == artifact.png_sha256 == sha256(artifact.png).hexdigest()
print(artifact.png_sha256)
~~~

Run this from the checkout or source archive root. The fixture supplies known digests. A deployment supplies corresponding expected digests from its trusted selection channel. The builder takes a whole-second aware UTC `datetime`, checks graph binding and freshness, and returns a `PortfolioExport` whose `metadata` and `png` values are immutable bytes. It also exposes `png_sha256`, `width`, and `height`. Supply rows and columns in the intended presentation order. The builder returns bytes in memory and leaves file writes to the caller. [Python API](python-api.md)
