"""Publish the portable browser replay of the Python-generated reading comparison."""

from __future__ import annotations

from hashlib import sha256
from html import escape
import json
from pathlib import Path

PAGE = "reading-demo.html"
CAPSULE = "reading-surfaces.json"
OUTPUT_JSON = "reading-portfolio.json"
OUTPUT_PNG = "reading-portfolio.png"
DRIVER = "reading-demo.js"


def publish(project: Path, web: Path, manifest: dict, forms: dict) -> dict:
    """Validate and publish the exact comparison and its offline interaction."""
    source = project / "examples" / "heading-index"
    snapshot, png, surfaces = ((source / name).read_bytes() for name in (OUTPUT_JSON, OUTPUT_PNG, CAPSULE))
    report, examples = json.loads(snapshot), json.loads(surfaces)
    if (
        report["png"]["sha256"] != sha256(png).hexdigest()
        or report["columns"][0]["registry_sha256"] != manifest["registry_sha256"]
        or report["columns"][0]["graph_sha256"] != manifest["graph_sha256"]
        or report["at"] != manifest["at"]
        or set(examples) != {row["label"] for row in report["rows"]}
        or any(examples[row["label"]]["envelopes"]["b"] != row["code"] for row in report["rows"])
        or any(examples[label]["envelopes"] != forms[label]["envelopes"] for label in examples.keys() & forms.keys())
    ):
        raise ValueError("reading comparison differs from the selected heading fixture")
    locations = {
        label: {
            "anchor": row["anchor"], "parent": row["parent"],
            "number": forms[label]["number"], "emoji_prefix": forms[label]["emoji_prefix"],
        }
        for label, row in manifest["headings"].items() if label in examples
    }
    embedded = json.dumps(
        {"comparison": report, "examples": examples, "locations": locations}, ensure_ascii=False,
        separators=(",", ":"),
    ).replace("<", "\\u003c")
    lesson_html = page(report["rows"], embedded).encode("utf-8")
    assets = web / "assets"
    outputs = {
        web / PAGE: lesson_html,
        assets / OUTPUT_JSON: snapshot,
        assets / OUTPUT_PNG: png,
        assets / DRIVER: (project / "scripts" / DRIVER).read_bytes(),
    }
    for path, data in outputs.items():
        with path.open("xb") as stream:
            stream.write(data)
    return {"page": PAGE, "cases": len(examples), "columns": len(report["columns"]),
            "png_sha256": report["png"]["sha256"]}


def page(rows: list[dict], embedded: str) -> str:
    options = "".join(f'<option>{escape(row["label"])}</option>' for row in rows)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Replay a CallSigner heading lookup</title>
<style>
:root {{color-scheme:light; color:#171717; background:#f5f5f5; font:1rem/1.5 system-ui,sans-serif}}
* {{box-sizing:border-box}}
body {{max-width:68rem; margin:0 auto; padding:1rem clamp(1rem,4vw,3rem) 3rem}}
a {{color:#a12427; text-underline-offset:.14em}}
nav {{display:flex; flex-wrap:wrap; gap:.4rem 1.3rem; margin:.4rem 0 2rem}}
h1 {{font-size:clamp(2rem,5.5vw,3.5rem); line-height:1.08; letter-spacing:-.03em; margin:0 0 .75rem}}
header p {{max-width:62ch; margin:0 0 1.5rem}}
h2 {{margin:.15rem 0 .65rem}}
form, article, figure {{background:white; padding:clamp(.9rem,2vw,1.4rem); border:1px solid #d4d4d4; border-radius:.6rem}}
.controls, .results {{display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr)); gap:.75rem}}
label {{display:block; font-weight:650}}
select, textarea, button {{font:inherit; max-width:100%; border:1px solid #737373; border-radius:.3rem; padding:.5rem .62rem}}
select, textarea {{width:100%; margin:.2rem 0 .55rem; background:white; color:inherit}}
textarea, code {{font-family:ui-monospace,monospace; overflow-wrap:anywhere}}
button {{color:white; background:#252525; cursor:pointer}}
button:hover {{background:#a12427}}
:focus-visible {{outline:3px solid #a12427; outline-offset:3px}}
.help, small {{font-size:.87rem; color:#454545}}
#message {{min-height:1.5rem}}
article p {{margin:.3rem 0}}
article[data-outcome="typed"] {{border-top:5px solid #a12427}}
article[data-outcome="registry-only"] {{border-top:5px solid #626262}}
article[data-outcome="absent"], article[data-outcome="out-of-scope"] {{border-top:5px solid #b8b8b8}}
h3 {{margin:0}}
figure {{margin:1.5rem 0 0}}
figure img {{max-width:100%; height:auto; display:block; margin:.9rem 0; filter:grayscale(1)}}
#reading-preview {{font-weight:700; margin:.1rem 0 .65rem}}
#reading-preview span {{filter:grayscale(1)}}
#query-envelope[data-surface="e"] {{filter:grayscale(1)}}
</style>
<script type="application/json" id="reading-data">{embedded}</script>
<script src="assets/{DRIVER}" defer></script>
</head>
<body>
<nav><a href="index.html">Read the manuscript</a><a href="heading-index.html">Browse all heading callsigns</a></nav>
<header>
<h1>Trace a heading callsign</h1>
<p>Choose a published envelope and replay the package’s result across three pinned views.
Change the surface to see a different spelling of the same scoped value.</p>
</header>
<main>
<form id="reading-form">
<div class="controls">
<div><label for="query-example">Published example</label><select id="query-example">{options}</select></div>
<div><label for="query-surface">Surface</label><select id="query-surface">
<option value="b">z-base-32</option><option value="v">Voice proquints</option><option value="e">Emoji</option>
</select></div>
</div>
<p id="reading-preview" hidden></p>
<label for="query-envelope">Exact envelope</label>
<textarea id="query-envelope" rows="2" maxlength="384" spellcheck="false" autocapitalize="off"></textarea>
<p class="help">This page replays the checked examples. The Python comparison command accepts any canonical envelope.</p>
<button type="submit">Compare selected snapshots</button>
<button type="button" id="copy-envelope">Copy envelope</button>
</form>
<p id="message" role="status"></p>
<div id="reading-results" class="results"></div>
<figure>
<h2>Reproduce the output</h2>
<p><a href="assets/{OUTPUT_JSON}" download>Download canonical JSON</a> ·
<a href="assets/{OUTPUT_PNG}" download>Download exact PNG</a></p>
<img src="assets/{OUTPUT_PNG}" alt="Package-generated matrix comparing INFO, LEAK, and Harbor INSPECT across Full, Main graph, and Main paired">
<figcaption>The JSON carries each selected digest and the SHA-256 of these exact PNG bytes.</figcaption>
</figure>
</main>
</body>
</html>
"""
