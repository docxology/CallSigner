"""Check that the citation and deposit drafts agree with the manuscript edition."""

from html import escape
from pathlib import Path
import re
import sys

import yaml


ROOT = Path(__file__).resolve().parents[1]
ABSTRACT = "manuscript/00_abstract.md"
INLINE_MARKUP = re.compile(r"[`*_\[\]]")
"""Markdown the plain HTML paragraphs of a deposit description cannot carry."""


def read_metadata(relative_path):
    return yaml.safe_load((ROOT / relative_path).read_text(encoding="utf-8"))


def abstract_description():
    """Return the manuscript abstract as deposit HTML: one paragraph element per paragraph."""
    heading, _, body = (ROOT / ABSTRACT).read_text(encoding="utf-8").partition("\n")
    if not heading.startswith("# Abstract "):
        raise ValueError(f"{ABSTRACT} must open with its Abstract heading")
    paragraphs = [" ".join(block.split()) for block in re.split(r"\n\s*\n", body) if block.strip()]
    if not paragraphs or any(INLINE_MARKUP.search(paragraph) for paragraph in paragraphs):
        raise ValueError("The abstract must be plain paragraphs for the deposit description")
    return "".join(f"<p>{escape(paragraph, quote=False)}</p>" for paragraph in paragraphs)


def check_metadata():
    manuscript = read_metadata("manuscript/config.yaml")
    citation = read_metadata("CITATION.cff")
    deposit = read_metadata("docs/publication/zenodo-preprint.json")["metadata"]
    paper = manuscript["paper"]
    publication = manuscript["publication"]
    preferred = citation["preferred-citation"]

    if {preferred["title"], deposit["title"]} != {paper["title"]}:
        raise ValueError("The manuscript title differs across citation or deposit metadata")
    if {citation["version"], preferred["version"], deposit["version"]} != {paper["version"]}:
        raise ValueError("The publication metadata has inconsistent edition versions")
    if str(preferred["year"]) != publication["year"]:
        raise ValueError("The manuscript citation has a different year")
    if citation["repository-code"] != publication["repository_url"]:
        raise ValueError("The citation and manuscript point at different repositories")
    if preferred.get("doi") != publication.get("doi"):
        raise ValueError("The preferred citation must use the manuscript's assigned DOI")

    authors = [
        (f"{author['given-names']} {author['family-names']}", author["orcid"])
        for author in preferred["authors"]
    ]
    if authors != [
        (author["name"], f"https://orcid.org/{author['orcid']}")
        for author in manuscript["authors"]
    ]:
        raise ValueError("The preferred citation has different creators or ORCID identifiers")
    creators = [
        {
            "name": f"{author['family-names']}, {author['given-names']}",
            "orcid": author["orcid"].removeprefix("https://orcid.org/"),
        }
        for author in preferred["authors"]
    ]
    if creators != deposit["creators"] or manuscript["keywords"] != deposit["keywords"]:
        raise ValueError("The deposit draft has different creators or keywords")
    if deposit["description"] != abstract_description():
        raise ValueError("The deposit description differs from the manuscript abstract")


def main():
    try:
        check_metadata()
    except (OSError, TypeError, KeyError, ValueError) as error:
        print(f"Publication metadata check failed. {error}", file=sys.stderr)
        return 1
    print("Manuscript, citation, and Zenodo draft metadata agree, including the abstract.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
