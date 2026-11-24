# Shared example helpers

Plain-script helpers for the worked examples. They are not a package API: each
script puts the `examples/` directory (resolved from `__file__`) on `sys.path`, so
`python examples/project/citation_evidence.py --check` works from any directory
and from an unpacked source distribution. Standard library and `callsigner` only.

## `projection.py`

Dependency-closed project selection under the rules in `docs/project-graph.md`:
every non-project record belongs to a project, and a dependency may not leave the
projects that contain its source.

- `dependency_closure(roots, targets_of)` closes task roots over relations; keys are opaque.
- `closure_in_project(graph, project_id, roots)` does so for canonical IDs and rejects a root outside the project.
- `restrict_project`, `project_view` narrow the project's `contains` edges to the retained members (an empty selection is legitimate).
- `registry_subset` plus `project_view` give the paired registry and graph; `project_view` with the full registry is the graph-only view.
- `graph_from_records`, `json_bytes` admit record dictionaries as a graph and keep the stable JSON bytes.

Used by `portfolios/replay.py`, `case_portfolios/replay.py`, `heading-index/reading_demo.py`, and (for graph admission) `supplement/replay.py` and `heading-index/replay.py`. The heading index keeps its own generation rule locally: one project contains every heading and no heading has a dependency, so there is nothing to close. The standalone cases keep local registry derivation from their published seed and name-keyed closure; only the closure and graph assembly are shared.

## `citations.py`

Checks shared by the Harbor sidecar and the standalone Workshop and Archive receipts.

- `Selection(name, registry_sha256, graph_sha256)` names and pins the view; `check_endpoints` binds it, resolves the citing and cited records, their task, authors, assignee and project, and requires the typed edges.
- `TypedEvidenceMissing` (`missing_records`, `missing_edges`): the selected graph lacks a record or edge. A narrower view may legitimately raise this.
- `DocumentEvidenceFailure`: bytes (`bind_document`), locator (`section_lines`), quotation (`check_quotation`) or link (`check_link`) mismatch.
- A resolved record with the wrong identity or kind, or a pin mismatch, raises the base `CitationError` (a `ValueError`) and is neither class.

Fixture conventions stay explicit and differ. Harbor: exact `## <title>` headings, a quotation present in the cited section and as a `> ` line in the citing one, any line containing the link. Standalone cases: ASCII-slug locators, a quotation that must be unique, exactly one line that starts with `[` and ends with the link. Harbor pins the registry and graph SHA-256 from `codes.json`; a standalone case reports a missing record as an `unavailable` view but treats a missing edge between present records as a fixture error.
