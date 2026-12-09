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
