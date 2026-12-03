"""Check that the citation and deposit drafts agree with the manuscript edition."""

import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]


def read_metadata(relative_path):
    return json.loads((ROOT / relative_path).read_text(encoding="utf-8"))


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


def main():
    try:
        check_metadata()
    except (OSError, TypeError, KeyError, ValueError) as error:
        print(f"Publication metadata check failed. {error}", file=sys.stderr)
        return 1
    print("Manuscript, citation, and Zenodo draft metadata agree.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
