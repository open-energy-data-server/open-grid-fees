# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later

import io
import zipfile

import pytest
from open_grid_fees import mastr


def _xml(root: str, tag: str, rows: list[dict[str, str]]) -> bytes:
    """Returns a table of the export, which is UTF-16 like the real one."""
    records = "".join(
        f"<{tag}>" + "".join(f"<{k}>{v}</{k}>" for k, v in row.items()) + f"</{tag}>"
        for row in rows
    )
    return f"<?xml version='1.0' encoding='UTF-16'?><{root}>{records}</{root}>".encode(
        "utf-16"
    )


DUISBURG = "SNB916123648602"
NEW = "SNB940437318166"


def _export() -> zipfile.ZipFile:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "MarktakteureUndRollen.xml",
            _xml(
                "MarktakteureUndRollen",
                "MarktakteurUndRolle",
                [
                    {
                        "MarktakteurMastrNummer": DUISBURG,
                        "Marktrolle": "Anschlussnetzbetreiber",
                        "Marktpartneridentifikationsnummer": "9900154000008",
                    },
                    {
                        "MarktakteurMastrNummer": "ABR123456789012",
                        "Marktrolle": "Anlagenbetreiber",
                    },
                ],
            ),
        )
        archive.writestr(
            "Marktakteure_1.xml",
            _xml(
                "Marktakteure",
                "Marktakteur",
                [
                    {
                        "MastrNummer": DUISBURG,
                        "Firmenname": "Netze Duisburg GmbH ＆ Co. KG",
                        "Ort": "Duisburg",
                    },
                    {"MastrNummer": "ABR123456789012", "Firmenname": "Private Person"},
                ],
            ),
        )
        archive.writestr(
            "Netzanschlusspunkte_1.xml",
            _xml(
                "Netzanschlusspunkte",
                "Netzanschlusspunkt",
                [
                    {
                        "LokationMaStRNummer": "SEL1",
                        "NetzbetreiberMaStRNummer": DUISBURG,
                    },
                    {
                        "LokationMaStRNummer": "SEL2",
                        "NetzbetreiberMaStRNummer": DUISBURG,
                    },
                    {"LokationMaStRNummer": "SEL3", "NetzbetreiberMaStRNummer": NEW},
                ],
            ),
        )
        # split into two files like the real export
        for number, units in (
            (1, [("47051", "SEL1"), ("47051", "SEL2")]),
            (2, [("47051", "SEL3"), ("41061", "SEL3"), ("4105", "SEL3")]),
        ):
            archive.writestr(
                f"EinheitenSolar_{number}.xml",
                _xml(
                    "EinheitenSolar",
                    "EinheitSolar",
                    [
                        {"Postleitzahl": z, "LokationMaStRNummer": loc}
                        for z, loc in units
                    ],
                ),
            )
    return zipfile.ZipFile(buffer)


def test_build_tables():
    operators, postcodes = mastr.build_tables(_export())
    assert postcodes == [
        {
            "zip_code": "41061",
            "operator_mastr_number": NEW,
            "units": 1,
            "share": 1.0,
            "main_operator": 1,
        },
        {
            "zip_code": "47051",
            "operator_mastr_number": DUISBURG,
            "units": 2,
            "share": 0.6667,
            "main_operator": 1,
        },
        {
            "zip_code": "47051",
            "operator_mastr_number": NEW,
            "units": 1,
            "share": 0.3333,
            "main_operator": 0,
        },
    ]
    # one main postcode each, the lower MaStR number first
    assert [o["operator_mastr_number"] for o in operators] == [DUISBURG, NEW]
    duisburg = operators[0]
    assert duisburg["name"] == "Netze Duisburg GmbH & Co. KG"
    assert duisburg["bdew_code"] == "9900154000008"
    assert duisburg["main_zip_code_share"] == 0.5
    # operators without the role are kept, private persons are not
    assert operators[1]["name"] == ""
    assert all(not o["operator_mastr_number"].startswith("ABR") for o in operators)


def test_an_export_without_assignments_fails():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "EinheitenSolar_1.xml",
            _xml("EinheitenSolar", "EinheitSolar", [{"Postleitzahl": "47051"}]),
        )
    with pytest.raises(ValueError, match="no solar unit"):
        mastr.build_tables(zipfile.ZipFile(buffer))


class Download:
    """A response to a download of the export."""

    def __init__(self, status: int, content: bytes = b"", content_range: str = ""):
        self.status_code = status
        self.content = content
        self.headers = {"Content-Range": content_range} if content_range else {}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)

    def iter_content(self, chunk_size):
        yield self.content

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class Http:
    def __init__(self, response: Download):
        self.response = response
        self.headers: list[dict] = []

    def get(self, url, headers=None, **kwargs):
        self.headers.append(headers or {})
        return self.response


URL = "https://download.marktstammdatenregister.de/Gesamtdatenexport_20261209_26.2.zip"


def test_download_resumes_a_partial_file(tmp_path):
    (tmp_path / "Gesamtdatenexport_20261209_26.2.part").write_bytes(b"abc")
    (tmp_path / "Gesamtdatenexport_20261101_26.1.zip").write_bytes(b"old")
    http = Http(Download(206, b"def", "bytes 3-5/6"))
    path = mastr.download_export(http, URL, tmp_path)
    assert http.headers == [{"Range": "bytes=3-"}]
    assert path.read_bytes() == b"abcdef"
    assert [p.name for p in tmp_path.iterdir()] == [path.name]


def test_download_restarts_if_the_server_ignores_the_range(tmp_path):
    (tmp_path / "Gesamtdatenexport_20261209_26.2.part").write_bytes(b"abc")
    path = mastr.download_export(Http(Download(200, b"abcdef")), URL, tmp_path)
    assert path.read_bytes() == b"abcdef"


def test_download_of_a_complete_partial_file(tmp_path):
    (tmp_path / "Gesamtdatenexport_20261209_26.2.part").write_bytes(b"abcdef")
    path = mastr.download_export(Http(Download(416)), URL, tmp_path)
    assert path.read_bytes() == b"abcdef"


def test_download_resumed_at_another_position_fails(tmp_path):
    (tmp_path / "Gesamtdatenexport_20261209_26.2.part").write_bytes(b"abc")
    with pytest.raises(ValueError, match="another position"):
        mastr.download_export(Http(Download(206, b"x", "bytes 0-0/6")), URL, tmp_path)
