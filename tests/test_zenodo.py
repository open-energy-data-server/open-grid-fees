# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later

import json
import shutil
from pathlib import Path

import pytest
import yaml
from open_grid_fees import zenodo

ROOT = Path(__file__).resolve().parent.parent


class Response:
    def __init__(self, status_code=200, body=None):
        self.status_code = status_code
        self.content = b"" if body is None else json.dumps(body).encode()
        self.text = self.content.decode()

    def json(self):
        return json.loads(self.content)


class FakeZenodo:
    """Answers the calls of the deposit API and records them."""

    def __init__(self, fail=None):
        self.calls = []
        self.fail = fail

    def request(self, method, url, headers, timeout, **kwargs):
        path = url.removeprefix(zenodo.SANDBOX)
        self.calls.append((method, path))
        assert headers["Authorization"] == "Bearer secret"
        if self.fail and self.fail in path:
            return Response(400, {"message": "bad"})
        bucket = {"bucket": f"{zenodo.SANDBOX}/api/files/b1"}
        if (method, path) == ("POST", "/api/deposit/depositions"):
            return Response(201, {"id": 2, "links": bucket, "files": []})
        if (method, path) == ("GET", "/api/records/1"):
            return Response(200, {"id": 5})
        if path == "/api/deposit/depositions/5/actions/newversion":
            latest = f"{zenodo.SANDBOX}/api/deposit/depositions/6"
            return Response(201, {"id": 5, "links": {"latest_draft": latest}})
        if (method, path) == ("GET", "/api/deposit/depositions/6"):
            old = {"links": {"self": f"{zenodo.SANDBOX}/api/files/b1/old.csv"}}
            return Response(200, {"id": 6, "links": bucket, "files": [old]})
        if path.endswith("/actions/publish"):
            return Response(202, {"id": 6, "doi": "10.5281/x.6", "links": {}})
        return Response(200 if method != "DELETE" else 204)


@pytest.fixture
def repository(tmp_path):
    for name in zenodo.DATA_FILES:
        (tmp_path / "data").mkdir(exist_ok=True)
        (tmp_path / "data" / name).write_text("x\n")
    for path in zenodo.EXTRA_FILES.values():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text("x\n")
    shutil.copy(ROOT / "CITATION.cff", tmp_path / "CITATION.cff")
    return tmp_path


def test_the_repository_has_every_file_of_a_release():
    assert len(zenodo.files(ROOT)) == len(zenodo.DATA_FILES) + len(zenodo.EXTRA_FILES)


def test_missing_files_are_named(repository):
    (repository / "data" / "grid_fees.csv").unlink()
    with pytest.raises(zenodo.ZenodoError, match="grid_fees.csv"):
        zenodo.files(repository)


def test_the_metadata_names_the_authors_and_licenses(repository):
    citation = yaml.safe_load((repository / "CITATION.cff").read_text())
    metadata = zenodo.record_metadata(citation, "0.1.0", "2026-12-15", "nfdi4energy")
    assert metadata["upload_type"] == "dataset"
    assert metadata["license"] == "cc-by-4.0"
    assert metadata["creators"][0] == {
        "name": "Sejdija, Jonathan",
        "affiliation": "FH Aachen University of Applied Sciences",
        "orcid": "0009-0009-3615-4160",
    }
    assert metadata["creators"][1] == {"name": "Open Grid Fees Contributors"}
    assert "Datenlizenz Deutschland" in metadata["notes"]
    assert "tree/v0.1.0" in metadata["related_identifiers"][0]["identifier"]
    assert metadata["communities"] == [{"identifier": "nfdi4energy"}]


def test_a_first_release_creates_a_record_and_leaves_a_draft(repository):
    http = FakeZenodo()
    api = zenodo.Zenodo("secret", zenodo.SANDBOX, http)
    draft = zenodo.release(api, repository, "0.1.0", "2026-12-15")
    assert draft["id"] == 2
    uploads = [p for m, p in http.calls if m == "PUT" and "/api/files/" in p]
    assert len(uploads) == len(zenodo.DATA_FILES) + len(zenodo.EXTRA_FILES)
    assert ("PUT", "/api/deposit/depositions/2") in http.calls
    assert not any(p.endswith("/publish") for _, p in http.calls)


def test_a_new_version_drops_the_files_of_the_previous_one(repository):
    http = FakeZenodo()
    api = zenodo.Zenodo("secret", zenodo.SANDBOX, http)
    published = zenodo.release(
        api, repository, "0.2.0", "2027-01-15", concept_id="1", publish=True
    )
    assert published["doi"] == "10.5281/x.6"
    assert ("DELETE", "/api/files/b1/old.csv") in http.calls
    deleted = http.calls.index(("DELETE", "/api/files/b1/old.csv"))
    first_upload = next(
        i for i, (m, p) in enumerate(http.calls) if m == "PUT" and "/api/files/" in p
    )
    assert deleted < first_upload
    assert http.calls[-1] == ("POST", "/api/deposit/depositions/6/actions/publish")


def test_errors_of_zenodo_stop_the_release(repository):
    api = zenodo.Zenodo("secret", zenodo.SANDBOX, FakeZenodo(fail="newversion"))
    with pytest.raises(zenodo.ZenodoError, match="400"):
        zenodo.release(api, repository, "0.2.0", "2027-01-15", concept_id="1")
