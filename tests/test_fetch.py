# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later

import hashlib

import pytest
import requests
from open_grid_fees import fetch
from open_grid_fees.sources import PriceSheet

SHEET = PriceSheet("SNB916123648602", "Netze Duisburg GmbH", 2026, "https://x/2026.pdf")
PAST = PriceSheet("SNB916123648602", "Netze Duisburg GmbH", 2020, "https://x/2020.pdf")
PDF = b"%PDF-1.7 price sheet"


class Response:
    def __init__(self, content: bytes, status: int = 200):
        self.content = content
        self.status_code = status
        self.headers = {"Content-Type": "text/html"}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} Forbidden")

    def iter_content(self, chunk_size):
        for start in range(0, len(self.content), chunk_size):
            yield self.content[start : start + chunk_size]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class Session:
    def __init__(self, responses: dict[str, Response]):
        self.responses = responses
        self.calls: list[str] = []

    def get(self, url, **kwargs):
        self.calls.append(url)
        return self.responses[url]


@pytest.fixture(autouse=True)
def no_pause(monkeypatch):
    monkeypatch.setattr(fetch, "REQUEST_PAUSE", 0)


def test_fetch_stores_the_sheet_by_its_hash(tmp_path):
    session = Session({SHEET.url: Response(PDF)})
    rows = fetch.fetch_sheets([SHEET], [], tmp_path, session, current_year=2026)
    sha256 = hashlib.sha256(PDF).hexdigest()
    assert rows[0]["sha256"] == sha256
    assert rows[0]["fetch_error"] == ""
    assert (tmp_path / f"{sha256}.pdf").read_bytes() == PDF


def test_past_years_are_fetched_once(tmp_path):
    session = Session({SHEET.url: Response(PDF), PAST.url: Response(PDF)})
    rows = fetch.fetch_sheets([SHEET, PAST], [], tmp_path, session, current_year=2026)
    rows = fetch.fetch_sheets([SHEET, PAST], rows, tmp_path, session, current_year=2026)
    assert session.calls == [SHEET.url, PAST.url, SHEET.url]
    assert len(rows) == 2


def test_failed_download_keeps_the_last_file(tmp_path):
    session = Session({SHEET.url: Response(PDF)})
    first = fetch.fetch_sheets([SHEET], [], tmp_path, session, current_year=2026)
    session.responses[SHEET.url] = Response(b"<html>Just a moment...</html>", 403)
    rows = fetch.fetch_sheets([SHEET], first, tmp_path, session, current_year=2026)
    assert rows[0]["sha256"] == first[0]["sha256"]
    assert "403" in rows[0]["fetch_error"]


def test_a_page_instead_of_a_pdf_fails(tmp_path):
    session = Session({SHEET.url: Response(b"<html>Just a moment...</html>")})
    rows = fetch.fetch_sheets([SHEET], [], tmp_path, session, current_year=2026)
    assert rows[0]["sha256"] == ""
    assert rows[0]["fetch_error"] == "no PDF but text/html"


def test_files_of_one_year_are_kept_apart(tmp_path):
    other = PriceSheet(
        SHEET.operator_mastr_number, SHEET.operator_name, 2026, "https://x/ns.pdf"
    )
    session = Session({SHEET.url: Response(PDF), other.url: Response(PDF + b"ns")})
    rows = fetch.fetch_sheets([SHEET, other], [], tmp_path, session, current_year=2027)
    rows = fetch.fetch_sheets(
        [SHEET, other], rows, tmp_path, session, current_year=2027
    )
    assert session.calls == [SHEET.url, other.url]
    assert [r["url"] for r in rows] == [SHEET.url, other.url]
    assert rows[0]["sha256"] != rows[1]["sha256"]


def test_a_lost_cache_keeps_the_last_file_if_the_download_fails(tmp_path):
    session = Session({PAST.url: Response(PDF)})
    first = fetch.fetch_sheets([PAST], [], tmp_path, session, current_year=2026)
    for file in tmp_path.iterdir():
        file.unlink()
    session.responses[PAST.url] = Response(b"", 503)
    rows = fetch.fetch_sheets([PAST], first, tmp_path, session, current_year=2026)
    assert session.calls == [PAST.url, PAST.url]
    assert rows[0]["sha256"] == first[0]["sha256"]
    assert rows[0]["fetched_at"] == first[0]["fetched_at"]
    assert "503" in rows[0]["fetch_error"]


def test_rows_of_an_older_version_get_the_current_columns(tmp_path):
    session = Session({PAST.url: Response(PDF)})
    first = fetch.fetch_sheets([PAST], [], tmp_path, session, current_year=2026)
    old = [{**first[0], "levels": "5", "operator_name": "Old name"}]
    del old[0]["read_error"]
    rows = fetch.fetch_sheets([PAST], old, tmp_path, session, current_year=2026)
    assert list(rows[0]) == fetch.SHEET_COLUMNS
    assert rows[0]["operator_name"] == PAST.operator_name


def test_a_too_large_file_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(fetch, "MAX_FILE_BYTES", 10)
    session = Session({SHEET.url: Response(PDF)})
    rows = fetch.fetch_sheets([SHEET], [], tmp_path, session, current_year=2026)
    assert rows[0]["sha256"] == ""
    assert "larger than 10 bytes" in rows[0]["fetch_error"]
    assert list(tmp_path.iterdir()) == []


MANUAL = PriceSheet(
    "SNB916123648602", "Netze Duisburg GmbH", 2026, "https://x/m.pdf", manual=True
)


def test_manual_sheets_are_never_downloaded(tmp_path):
    session = Session({})
    rows = fetch.fetch_sheets([MANUAL], [], tmp_path, session, current_year=2026)
    assert session.calls == []
    assert rows[0]["sha256"] == ""
    assert rows[0]["fetch_error"] == fetch.NOT_IMPORTED


def test_imported_sheets_are_kept_by_fetch(tmp_path):
    rows = fetch.import_sheet(MANUAL, PDF, [], tmp_path)
    sha256 = hashlib.sha256(PDF).hexdigest()
    assert rows[0]["sha256"] == sha256 and rows[0]["fetched_at"]
    assert (tmp_path / f"{sha256}.pdf").read_bytes() == PDF
    # the cache of the CI has no imported files; fetch keeps the row anyway
    again = fetch.fetch_sheets([MANUAL], rows, tmp_path / "ci", Session({}), 2026)
    assert again[0]["sha256"] == sha256
    assert again[0]["fetch_error"] == ""


def test_import_replaces_the_file_of_the_sheet(tmp_path):
    rows = fetch.import_sheet(MANUAL, PDF, [], tmp_path)
    rows = fetch.import_sheet(MANUAL, PDF + b" final", rows, tmp_path)
    assert len(rows) == 1
    assert rows[0]["sha256"] == hashlib.sha256(PDF + b" final").hexdigest()


def test_import_refuses_a_page(tmp_path):
    with pytest.raises(ValueError, match="no PDF"):
        fetch.import_sheet(MANUAL, b"<html>", [], tmp_path)
