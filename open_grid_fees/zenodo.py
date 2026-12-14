# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Publishes the dataset as a version of a Zenodo record.

The record holds the data files only, not the code: the data are licensed under
CC BY 4.0 (and DL-DE-BY-2.0 for the files derived from the MaStR), the code under the
AGPL. Each release is a new version of one record; its concept DOI always resolves to
the latest version.
"""

import logging
from pathlib import Path

import requests
import yaml

from open_grid_fees.fetch import USER_AGENT

log = logging.getLogger(__name__)

ZENODO = "https://zenodo.org"
SANDBOX = "https://sandbox.zenodo.org"
REPOSITORY = "https://github.com/open-energy-data-server/open-grid-fees"

DATA_FILES = [
    "grid_fees.csv",
    "time_windows.csv",
    "price_sheets.csv",
    "coverage.csv",
    "operators.csv",
    "postcode_operators.csv",
    "metadata.json",
]
# uploaded name: path in the repository
EXTRA_FILES = {
    "data.md": "docs/data.md",
    "CITATION.cff": "CITATION.cff",
    "LICENSE-CC-BY-4.0.txt": "LICENSES/CC-BY-4.0.txt",
    "LICENSE-DL-DE-BY-2.0.txt": "LICENSES/DL-DE-BY-2.0.txt",
    "LICENSE-CC0-1.0.txt": "LICENSES/CC0-1.0.txt",
}

DESCRIPTION = """<p>Grid fees of German electricity distribution system operators (DSOs),
read from the price sheets they publish, with their sources and the postcodes each DSO
serves.</p>
<ul>
<li><code>grid_fees.csv</code>: the fees per DSO, year, customer group and voltage
level: RLM power and energy prices (below and from 2,500 full load hours), SLP base and
energy prices, and the fees of controllable devices under &sect; 14a EnWG (modules 1, 2
and 3).</li>
<li><code>time_windows.csv</code>: the daily windows of the high and low tariff of
&sect; 14a module 3.</li>
<li><code>price_sheets.csv</code>: every price sheet read, with its URL and SHA-256.</li>
<li><code>operators.csv</code>, <code>postcode_operators.csv</code>: the DSOs and the
postcodes they serve, derived from the Marktstammdatenregister (MaStR).</li>
<li><code>coverage.csv</code>: the share of postcodes covered per year and customer
group.</li>
<li><code>metadata.json</code>: metadata of all files in the OEMetadata standard 2.0;
<code>data.md</code> describes every column.</li>
</ul>
<p>Every value is checked before it enters the data (Anlage 4 StromNEV for RLM prices,
net and gross prices and the agreement of several parsers for SLP prices, the formulas of
the BNetzA for &sect; 14a). Values that fail a check are left out.</p>
<p>Licenses: <code>grid_fees.csv</code>, <code>time_windows.csv</code> and
<code>price_sheets.csv</code> CC BY 4.0; <code>operators.csv</code> and
<code>postcode_operators.csv</code> Datenlizenz Deutschland &ndash; Namensnennung &ndash;
2.0 (source: Bundesnetzagentur, Marktstammdatenregister, www.marktstammdatenregister.de;
modified); <code>coverage.csv</code> both; <code>metadata.json</code> CC0 1.0.</p>
<p>Code, issues and the list of price sheets: <a href="{repository}">{repository}</a>
(tag <code>v{version}</code>).</p>"""


class ZenodoError(Exception):
    pass


def creators(citation: dict) -> list[dict]:
    """The authors of CITATION.cff in the form of Zenodo."""
    result = []
    for author in citation["authors"]:
        if "family-names" in author:
            creator = {"name": f"{author['family-names']}, {author['given-names']}"}
        else:
            creator = {"name": author["name"]}
        if "affiliation" in author:
            creator["affiliation"] = author["affiliation"]
        if "orcid" in author:
            creator["orcid"] = author["orcid"].removeprefix("https://orcid.org/")
        result.append(creator)
    return result


def record_metadata(
    citation: dict, version: str, date: str, community: str | None = None
) -> dict:
    """The metadata of a version of the record."""
    metadata = {
        "upload_type": "dataset",
        "title": citation["title"],
        "creators": creators(citation),
        "description": DESCRIPTION.format(repository=REPOSITORY, version=version),
        "access_right": "open",
        "license": "cc-by-4.0",
        "keywords": citation.get("keywords", []),
        "version": version,
        "publication_date": date,
        "language": "eng",
        "related_identifiers": [
            {
                "identifier": f"{REPOSITORY}/tree/v{version}",
                "relation": "isSupplementTo",
                "resource_type": "software",
            }
        ],
        "notes": "operators.csv and postcode_operators.csv are licensed under the "
        "Datenlizenz Deutschland - Namensnennung - 2.0 (dl-de/by-2-0), see "
        "LICENSE-DL-DE-BY-2.0.txt.",
    }
    if community:
        metadata["communities"] = [{"identifier": community}]
    return metadata


def files(root: Path) -> dict[str, Path]:
    """The files of a version: uploaded name and path."""
    paths = {name: root / "data" / name for name in DATA_FILES}
    paths |= {name: root / path for name, path in EXTRA_FILES.items()}
    missing = [str(p) for p in paths.values() if not p.is_file()]
    if missing:
        raise ZenodoError(f"missing files: {', '.join(missing)}")
    return paths


class Zenodo:
    """The deposit API of Zenodo (or of its sandbox)."""

    def __init__(self, token: str, base: str = ZENODO, http=None):
        self.base = base.rstrip("/")
        self.http = http or requests.Session()
        self.headers = {"Authorization": f"Bearer {token}", "User-Agent": USER_AGENT}

    def call(self, method: str, url: str, **kwargs) -> dict:
        if not url.startswith("http"):
            url = self.base + url
        response = self.http.request(
            method, url, headers=self.headers, timeout=300, **kwargs
        )
        if response.status_code >= 400:
            raise ZenodoError(
                f"{method} {url}: {response.status_code} {response.text[:500]}"
            )
        return response.json() if response.content else {}

    def draft(self, concept_id: str | None) -> dict:
        """A new deposition, or a new version of the record with the concept id,
        without the files of the previous version."""
        if not concept_id:
            return self.call("POST", "/api/deposit/depositions", json={})
        latest = self.call("GET", f"/api/records/{concept_id}")
        new = self.call(
            "POST", f"/api/deposit/depositions/{latest['id']}/actions/newversion"
        )
        draft = self.call("GET", new["links"]["latest_draft"])
        for file in draft.get("files", []):
            self.call("DELETE", file["links"]["self"])
        return draft

    def upload(self, draft: dict, paths: dict[str, Path]) -> None:
        for name, path in paths.items():
            with path.open("rb") as content:
                self.call("PUT", f"{draft['links']['bucket']}/{name}", data=content)
            log.info("uploaded %s", name)

    def describe(self, draft: dict, metadata: dict) -> None:
        self.call(
            "PUT",
            f"/api/deposit/depositions/{draft['id']}",
            json={"metadata": metadata},
        )

    def publish(self, draft: dict) -> dict:
        return self.call(
            "POST", f"/api/deposit/depositions/{draft['id']}/actions/publish"
        )


def release(
    zenodo: Zenodo,
    root: Path,
    version: str,
    date: str,
    concept_id: str | None = None,
    community: str | None = None,
    publish: bool = False,
) -> dict:
    """Uploads the dataset as a new version (or a new record without concept_id) and
    returns the deposition: published if publish, else a draft to review on Zenodo."""
    citation = yaml.safe_load((root / "CITATION.cff").read_text())
    paths = files(root)
    draft = zenodo.draft(concept_id)
    zenodo.upload(draft, paths)
    zenodo.describe(draft, record_metadata(citation, version, date, community))
    return zenodo.publish(draft) if publish else draft
