# CallSigner publication

The software follows [calendar versioning](../guides/versioning-and-releases.md).
The preferred citation and Zenodo record describe the published 1.0.1 paper.
The development overview in `docs/manuscript/` has its own software version.

Review editions show the UTC render date. Set a fixed edition date for the approved publication.
Keep the exact software commit, manuscript edition, and
rendering provenance together so readers can identify the artifact cited.
The 1.0.1 edition is published as Zenodo record
[24955337](https://zenodo.org/records/24955337) with the version DOI
`10.5281/zenodo.24955337`; the concept DOI `10.5281/zenodo.24908939` always resolves to the latest
edition. Its PDF, `CallSigner-1.0.1.pdf` with SHA-256
`5dace149a297399e89e19bd1591746be3bd3db20c7cd757e39c9d2eef5451c6e`, is associated
with Template commit `1e53f1c9d4da89cbb0ca41ab75e28e1500de471c`.
The [release record](zenodo-preprint.json) names source commit
`ffc76a4b4955363c9ab169dfdfa6fc74f87d928d`. The `v1.0.1` tag points to
`405d0bef3497167c276e64ed5a145f96a760eb87`. Those commits have different
histories and the same tracked tree, `74e4b9a14fcf1853c00ee40d98946a0d6eb43321`.
Use the published checksum to verify the PDF itself.

The 1.0.0 edition is Zenodo record [24908940](https://zenodo.org/records/24908940)
with the version DOI `10.5281/zenodo.24908940`. Its PDF, `CallSigner-1.0.0.pdf` with SHA-256
`1c2abeeedeca00e8f3236d1d751f820c9c9bc95cbba4b5306d2249dc18ace75d`, was rendered
from the `v1.0.0` tag with the same Template commit.
[Release notes](../../CHANGELOG.md) · [Manuscript source](../../manuscript/config.yaml)

## Prepare the review

1. Inspect the proposed source diff, the release metadata, notices, sample
   inputs, and the exact files intended for publication. A GitHub visibility
   change exposes repository history and associated material. Review that
   history before approving the visibility change. The manuscript can be
   deposited manually while the development repository is private.
   [Third-party notices](../../THIRD_PARTY_NOTICES.md) ·
   [Zenodo GitHub integration](https://support.zenodo.org/help/en-gb/24-github-gitlab-integration/127-which-github-permissions-do-you-request-and-why)
2. Qualify one clean source commit. Run the source gates across the supported
   Python versions. Build the wheel and sdist from two independent clean
   checkouts under umasks `022` and `077`. Use the release commit's
   `SOURCE_DATE_EPOCH` and the same toolchain, installed from
   `constraints.txt`. Compare both SHA-256 digests across builds. Run strict
   Twine and the offline installed and unpacked-source replays. [Software validation](../testing.md)
3. Render the exact committed edition with the reviewed Template pin and its
   offline inputs. Record the Template commit and the deposited PDF's SHA-256
   with the edition above. Check every PDF page, the combined HTML, section links, and
   offline assets. Retain the producer receipt and the separate visual
   review. [Rendering guide](../manuscript-build.md) ·
   [Portfolio publication qualification](https://github.com/docxology/CallSigner/issues/66)
4. Assemble the review files. Include the PDF, complete offline HTML if
   approved, selected supplementary material, and a SHA-256 manifest. Keep
   host paths, raw logs, local environments, and private attestations in the
   review workspace. If the offline HTML is included, retain its bundled
   notices and include the applicable terms for the exported New Computer
   Modern fonts. [Rendered asset notices](../../THIRD_PARTY_NOTICES.md#fonts-and-rendered-editions)

## Integrate reviewed source

The repository can accept a reviewed source change while public release work
continues. Record the reviewed commit and gate evidence in the pull request.
Verify writer ownership and both branch tips before integration.
After merge, use the integrated commit as the source reference. If its
identity differs from the reviewed commit, bind any published artifacts and
release verification to the actual release commit.

## Publish the approved edition

1. Review the [draft Zenodo preprint metadata](zenodo-preprint.json). Confirm
   the creator, title, version, access, and rights on the exact deposited
   files. The description is the manuscript abstract, one HTML paragraph per
   paragraph, and `scripts/check_publication.py` refuses any difference. The draft specifies MIT for CallSigner first-party material.
   Preserve attribution and terms for any redistributed third-party
   material. If the deposit contains separately licensed components, record
   their licenses in Zenodo alongside the first-party license. Set the actual
   publication date in Zenodo at deposit.
   [Zenodo license metadata](https://help.zenodo.org/docs/deposit/describe-records/licenses/) ·
   [Zenodo deposit metadata](https://developers.zenodo.org/#representation)
2. If the edition should carry its DOI, reserve the **version DOI** in the
   approved Zenodo draft. Enter the bare value in `publication.doi` in
   `manuscript/config.yaml` and in the manuscript entry of `CITATION.cff`.
   Pin `paper.date` to the approved edition date. Build and review the
   DOI-bearing PDF and HTML from the resulting clean
   source. Retain the final hashes. A reserved DOI resolves once the record
   is published. [Reserve a DOI](https://help.zenodo.org/docs/deposit/describe-records/reserve-doi/) ·
   [Zenodo DOI versioning](https://zenodo.org/help/versioning)
3. Confirm that the default branch contains the approved source before
   changing repository visibility. Verify that any existing release draft
   targets the approved commit and carries the matching artifacts before
   publishing the release tag. Publish the Zenodo record with the approved
   PDF and supplementary files. Add the exact public software release URL as
   a related identifier where applicable.
4. Read back both public records. Verify the release tag's source commit,
   downloadable hashes, manuscript version DOI, and links between paper and
   software. Record public availability in the manuscript metadata and
   requalify any artifact that changes. Future manuscript citations should
   use the version DOI when they depend on specific files.
