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

All specification fields within a column or row are strings. Snapshot paths must be nonempty and free of NUL characters. If you use relative paths, keep the specification and snapshots in their original layout when moving the inputs. A column label can have up to 16 characters and a row label up to 20. Labels are distinct within the corresponding axis. The display profile supports uppercase ASCII letters, digits, spaces, and the punctuation `-_.:/()+`. The title follows the same alphabet. Use at least one character and omit surrounding space in the title and all labels. Labels describe the operator's selection. Resolved callsigns come from the selected registry and can differ between columns.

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

## Export and audit a publication portfolio

Compare three Harbor selections on the complete project roster. Start with the public fixture and its published pins. Run from an installed checkout or source archive.

~~~sh
mkdir -p build
python examples/portfolios/replay.py --emit build/harbor-publication-inputs
python - <<'PY'
import json
from pathlib import Path

fixture = json.loads(Path("examples/project/codes.json").read_bytes())
approved = json.loads(Path("examples/portfolios/results.json").read_bytes())
assert fixture["at"] == approved["as_of"]
names = ("HARBOR", "INSPECT", "PUBLISH", "CHECKLIST", "GUIDE", "FIELD", "REVIEW")
choices = (("FULL", "full", "full"), ("FIELD", "field", "paired"), ("REVIEW", "review", "paired"))
columns = []
for label, view, packaging in choices:
    bundle = approved["portfolios"][view]["bundles"][packaging]
    columns.append({
        "label": label,
        **{key: bundle[key] for key in ("registry", "registry_sha256", "graph", "graph_sha256")},
    })
spec = {
    "format": "callsigner-portfolio-export-input-v1",
    "title": "HARBOR PUBLICATION EVIDENCE",
    "at": approved["as_of"],
    "columns": columns,
    "rows": [{"label": name, "code": fixture["codes"][name]["surfaces"]["b"]} for name in names],
}
path = Path("build/harbor-publication-inputs/publication.input.json")
with path.open("x", encoding="utf-8") as stream:
    json.dump(spec, stream, ensure_ascii=False, sort_keys=True, indent=2)
    stream.write("\n")
PY
callsigner portfolio export build/harbor-publication-inputs/publication.input.json \
  --output-dir build/harbor-publication > build/harbor-publication-receipt.json
~~~

Both output directories must be new. The published fixture selects Harbor namespace epoch 7 at `2026-11-17T12:00:00Z`. Snapshot paths resolve from the specification's directory. Full resolves all seven rows. Field resolves HARBOR, INSPECT, CHECKLIST, and FIELD. Review resolves HARBOR, PUBLISH, CHECKLIST, GUIDE, FIELD, and REVIEW. CHECKLIST appears in all three because both tasks use it. Review also retains FIELD because the checklist credits Field. [How selection closes over dependencies](../examples/portfolios/README.md)

Read the structured artifact for relation checks. The following script verifies the output pair against the local CLI receipt, then follows the publication task and both document credits by UUID in the Review column.

~~~sh
python - <<'PY'
import json
from pathlib import Path

from callsigner.portfolio import verify_export

root = Path("build/harbor-publication")
receipt = json.loads(Path("build/harbor-publication-receipt.json").read_bytes())
metadata = (root / "portfolio.json").read_bytes()
png = (root / "portfolio.png").read_bytes()
verified = verify_export(
    metadata, png,
    expected_metadata_sha256=receipt["metadata_sha256"],
    expected_png_sha256=receipt["png_sha256"],
)
assert (verified.rows, verified.columns) == (receipt["rows"], receipt["columns"]) == (7, 3)
report = json.loads(metadata)

review = [column["label"] for column in report["columns"]].index("REVIEW")
records = {row["label"]: row["cells"][review] for row in report["rows"]}
expected = {
    "HARBOR": "project", "PUBLISH": "task", "GUIDE": "document",
    "CHECKLIST": "document", "REVIEW": "entity", "FIELD": "entity",
}
for name, kind in expected.items():
    assert records[name]["status"] == "typed" and records[name]["kind"] == kind

def targets(name, relation):
    return {edge["target"] for edge in records[name]["relations"] if edge["relation"] == relation}

assert targets("HARBOR", "contains") == {records[name]["canonical_id"] for name in expected if name != "HARBOR"}
assert targets("PUBLISH", "uses") == {records[name]["canonical_id"] for name in ("GUIDE", "CHECKLIST")}
assert targets("PUBLISH", "assigned-to") == {records["REVIEW"]["canonical_id"]}
assert targets("GUIDE", "authored-by") == {records["REVIEW"]["canonical_id"]}
assert targets("CHECKLIST", "authored-by") == {records["FIELD"]["canonical_id"]}
print("The Review selection contains both publication dependencies and their recorded credits.")
PY
~~~

An editor may record an occurrence such as Access guide section 2 citing Field checklist section 1. Associate it with the citing revision, anchor, resolved source UUID, checked source revision, and locator in the editorial system. The two `uses` edges support the claim that the publication task depends on both document records. Verify the cited passage against the document revisions. Preserve editorial evidence alongside the portfolio when the handoff requires it. Run `python examples/project/citation_evidence.py --check` to verify the packaged Harbor quotation, locator, document hashes, and recorded relations under the Full selection. [Citation walkthrough](../examples/project/README.md#follow-the-project-and-a-citation) · [Citation evidence](../examples/project/citation-evidence.json)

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

The CLI requests permission mode `0700` when creating the new directory and publishes the JSON last as a completion marker. After an interruption, verify the pair using that marker and both expected hashes. If either file is missing or verification fails, keep any partial directory separate and rerun the same pinned specification into a fresh directory. Export refuses to overwrite an existing directory. On success, stdout returns `metadata_sha256`, `png_sha256`, `width`, `height`, `rows`, and `columns`. The first digest hashes the exact JSON bytes. The second hashes the exact PNG bytes.

## Verify a handoff

Keep the input specification and both outputs with their expected file digests. Keep the selected snapshots or arrange access to identical canonical content for replay. Select the canonical snapshot pins and evaluation time through a trusted application channel. Obtain expected output hashes through an independently trusted channel when checking a received handoff. A receipt copied alongside the files can support a self-consistency check. Authority for a receipt depends on how the recipient obtained it.

~~~sh
callsigner portfolio verify RECEIVED_DIRECTORY \
  --metadata-sha256 "$EXPECTED_METADATA_SHA256" \
  --png-sha256 "$EXPECTED_PNG_SHA256"
~~~

The command reads `portfolio.json` and `portfolio.png` from the directory. It checks both exact file digests, canonical version 1 metadata, row and column layout, the embedded PNG digest, and the PNG's dimensions and chunk framing. The JSON receipt reports `verified: true` with the file digests, row and column counts, and image dimensions. The verifier accepts up to 4 MiB of metadata and 2 MiB of PNG data. To check the reported lookups or their source snapshots, use the selection and replay checks below.

| Check | What to compare |
| --- | --- |
| Received files | Hash the original PNG and JSON bytes. Compare each result with the corresponding expected digest. Also compare the PNG hash with `png.sha256` in the JSON. |
| Selection | Match the ordered labels and envelopes, canonical registry and graph pins per column, and UTC instant against the approved specification. If an exact specification receipt is published, compare the original specification bytes too. |
| Replay | Run the same specification against the admitted snapshots in a fresh output directory. Compare both resulting artifacts byte for byte. |
| Application evidence | Inspect UUIDs, kinds, and relations in the JSON. Obtain authorization, document or citation evidence, and identity attestations through the application that controls them. |

PNG viewers and editors may re-encode an image without changing its visible contents. Hash the original file. The rendered grid presents selected names, kinds and lookup stages. The JSON additionally retains the original envelopes, pins, UUIDs, titles and relations. Verify both representations even when two images look identical.

The delivery decision covers both files and any separate specification or snapshots. Among other details, a graph-only column can disclose a callsign and UUID as `registry-only`. A paired projection can omit that binding from its registry. A shared absence or scope pattern may also reveal a selection choice. Confirm that the recipient can receive the selected data and any source pins or locators included in the handoff. [Portfolio packaging](../examples/portfolios/README.md)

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
assert artifact.metadata_sha256 == sha256(artifact.metadata).hexdigest()
assert metadata["png"]["sha256"] == artifact.png_sha256 == sha256(artifact.png).hexdigest()
print(artifact.png_sha256)
~~~

Run this from the checkout or source archive root. The fixture supplies known digests. A deployment supplies corresponding expected digests from its trusted selection channel. The builder takes a whole-second aware UTC `datetime`, checks graph binding and freshness, and returns a `PortfolioExport` whose `metadata` and `png` values are immutable bytes. It also exposes `metadata_sha256`, `png_sha256`, `width`, and `height`. Supply rows and columns in the intended presentation order. The builder returns bytes in memory and leaves file writes to the caller. [Python API](python-api.md)

Call `verify_export(metadata, png, expected_metadata_sha256=..., expected_png_sha256=...)` with the received bytes and the two independently trusted digests. It returns a frozen `PortfolioReceipt` with the same six digest and layout fields reported by export. [Python API](python-api.md#portfolio-export)
