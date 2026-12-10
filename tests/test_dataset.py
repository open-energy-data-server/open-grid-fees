# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later

import hashlib

import pytest
from open_grid_fees import dataset
from open_grid_fees.fetch import SHEET_COLUMNS

from tests.sheets import ROWS_WRAPPED, SLP_NET_AND_GROSS


def _sheet(number="SNB916123648602", year="2026", sha256="abc", rlm_levels="", slp=""):
    return {
        "operator_mastr_number": number,
        "operator_name": "Netze Duisburg GmbH",
        "year": year,
        "url": f"https://x/{sha256}.pdf",
        "sha256": sha256,
        "fetched_at": "2026-12-09T10:00:00+00:00",
        "fetch_error": "",
        "rlm_levels": rlm_levels,
        "slp": slp,
        "modules_14a": "",
        "read_error": "",
    }


VALID = "Gültig ab 1. Januar 2026"
HS = """
Hochspannung                  5,13  5,21   134,04  0,05
"""
MS = """
Mittelspannung                10,96  6,46   134,52  1,52
"""


def read_by_name(cache_dir, name):
    path = cache_dir / f"{name}.pdf"
    return path.read_bytes() if path.exists() else None


@pytest.fixture
def cache(tmp_path, monkeypatch):
    # the cached test "PDFs" hold the text of the sheet
    monkeypatch.setattr(dataset, "pdf_text", lambda content: content.decode())
    # the test files are named by a short name instead of their hash
    monkeypatch.setattr(dataset, "read_cached", read_by_name)
    (tmp_path / "abc.pdf").write_text(VALID + ROWS_WRAPPED)
    (tmp_path / "slp.pdf").write_text(VALID + ROWS_WRAPPED + SLP_NET_AND_GROSS)
    # Modul 1, 2 and 3 for the SLP energy price of 9,32 ct/kWh
    (tmp_path / "modules.pdf").write_text(
        VALID
        + SLP_NET_AND_GROSS
        + "Modul 1 Pauschale Reduzierung -137,13\nModul 2 Arbeitspreis 3,73\n"
        + "Modul 3\nHochlasttarifstufe 13,98\nNiedriglasttarifstufe 2,42\n"
    )
    # Modul 3 with its windows
    (tmp_path / "windows.pdf").write_text(
        VALID
        + SLP_NET_AND_GROSS
        + "Modul 3\nHochlasttarifstufe 13,98\nNiedriglasttarifstufe 2,42\n"
        + "Q1 + Q4\nHT-Zeiten: 17:00-20:00 Uhr\n"
        + "NT-Zeiten: 00:00-06:00 Uhr | 22:00-24:00 Uhr\n"
    )
    (tmp_path / "gas.pdf").write_text("Preisblatt Gas 2026")
    (tmp_path / "old.pdf").write_text("Gültig ab 1. Januar 2023" + ROWS_WRAPPED)
    (tmp_path / "scan.pdf").write_text("  \n")
    # one file per voltage level, and a file that disagrees on a level
    (tmp_path / "hs.pdf").write_text(VALID + HS)
    (tmp_path / "ms.pdf").write_text(VALID + MS)
    (tmp_path / "ms2.pdf").write_text(
        VALID + MS.replace("10,96", "11,96").replace("134,52", "135,52")
    )
    return tmp_path


def test_build_fees_writes_one_row_per_price(cache):
    fees, sheets, _ = dataset.build_fees([_sheet()], cache)
    assert (sheets[0]["rlm_levels"], sheets[0]["slp"]) == ("3", "0")
    assert len(fees) == 3 * 4
    medium = [f for f in fees if f["voltage_level_name"] == "MS"]
    assert {
        (f["component"], f["utilisation"], f["unit"], f["value"]) for f in medium
    } == {
        ("power_price", "below_2500h", "EUR/kW/a", 10.96),
        ("energy_price", "below_2500h", "ct/kWh", 6.46),
        ("power_price", "from_2500h", "EUR/kW/a", 134.52),
        ("energy_price", "from_2500h", "ct/kWh", 1.52),
    }


def test_unreadable_and_missing_sheets(cache):
    fees, sheets, _ = dataset.build_fees(
        [_sheet(sha256="gas"), _sheet(number="SNB940437318166", sha256="")], cache
    )
    assert fees == []
    assert [(s["rlm_levels"], s["slp"]) for s in sheets] == [("0", "0"), ("", "")]
    assert [s["read_error"] for s in sheets] == ["", ""]


def test_sheets_of_another_year_and_scans_are_not_read(cache):
    fees, sheets, _ = dataset.build_fees(
        [_sheet(sha256="old"), _sheet(sha256="scan")], cache
    )
    assert fees == []
    assert [s["read_error"] for s in sheets] == [
        "the sheet does not name the year 2026",
        "the file has no text, e.g. a scan",
    ]


def test_build_fees_drops_old_columns(cache):
    old = {**_sheet(), "levels": "3"}
    del old["rlm_levels"], old["slp"]
    _, sheets, _ = dataset.build_fees([old], cache)
    assert list(sheets[0]) == SHEET_COLUMNS


def test_build_fees_writes_the_slp_prices(cache):
    fees, sheets, _ = dataset.build_fees([_sheet(sha256="slp")], cache)
    assert (sheets[0]["rlm_levels"], sheets[0]["slp"]) == ("3", "1")
    slp = [f for f in fees if f["customer_group"] == "slp"]
    assert [(f["component"], f["unit"], f["value"]) for f in slp] == [
        ("base_price", "EUR/a", 41.65),
        ("energy_price", "ct/kWh", 9.32),
    ]
    assert {(f["voltage_level"], f["utilisation"]) for f in slp} == {("", "")}
    assert fees[-2:] == slp


def test_build_fees_writes_the_modules_of_controllable_devices(cache):
    fees, sheets, _ = dataset.build_fees([_sheet(sha256="modules")], cache)
    assert sheets[0]["modules_14a"] == "1+2+3"
    controllable = [f for f in fees if f["customer_group"] == "controllable"]
    assert [(f["component"], f["unit"], f["value"]) for f in controllable] == [
        ("module_1_discount", "EUR/a", 137.13),
        ("module_2_energy_price", "ct/kWh", 3.73),
        ("module_3_energy_price_high", "ct/kWh", 13.98),
        ("module_3_energy_price_low", "ct/kWh", 2.42),
    ]
    assert dataset.has_fees(sheets[0], "controllable")


def test_build_fees_writes_the_windows_of_modul_3(cache):
    _, sheets, windows = dataset.build_fees([_sheet(sha256="windows")], cache)
    assert sheets[0]["modules_14a"] == "3"
    assert [
        (w["quarter"], w["tariff"], w["start"], w["end"], w["source_sha256"])
        for w in windows
    ] == [
        (1, "high", "17:00", "20:00", "windows"),
        (1, "low", "00:00", "06:00", "windows"),
        (1, "low", "22:00", "24:00", "windows"),
        (4, "high", "17:00", "20:00", "windows"),
        (4, "low", "00:00", "06:00", "windows"),
        (4, "low", "22:00", "24:00", "windows"),
    ]
    assert set(windows[0]) == set(dataset.WINDOW_COLUMNS)


def test_sheets_without_windows_have_none(cache):
    _, _, windows = dataset.build_fees([_sheet(sha256="modules")], cache)
    assert windows == []


def test_build_fees_keeps_the_windows_of_a_missing_file(cache):
    _, _, windows = dataset.build_fees([_sheet(sha256="windows")], cache)
    (cache / "windows.pdf").unlink()
    previous = [{k: str(v) for k, v in w.items()} for w in windows]
    _, _, again = dataset.build_fees([_sheet(sha256="windows")], cache, [], previous)
    assert again == previous


def test_sheets_without_modules_have_no_controllable_fees(cache):
    fees, sheets, _ = dataset.build_fees([_sheet(sha256="slp")], cache)
    assert sheets[0]["modules_14a"] == ""
    assert not [f for f in fees if f["customer_group"] == "controllable"]


POSTCODES = [
    {
        "zip_code": "47051",
        "operator_mastr_number": "SNB916123648602",
        "main_operator": "1",
    },
    {
        "zip_code": "47051",
        "operator_mastr_number": "SNB940437318166",
        "main_operator": "0",
    },
    {
        "zip_code": "41061",
        "operator_mastr_number": "SNB940437318166",
        "main_operator": "1",
    },
]


def test_files_of_one_year_are_merged(cache):
    fees, sheets, _ = dataset.build_fees(
        [_sheet(sha256="hs"), _sheet(sha256="ms")], cache
    )
    assert [s["rlm_levels"] for s in sheets] == ["1", "1"]
    assert {(f["voltage_level"], f["source_sha256"]) for f in fees} == {
        (3, "hs"),
        (5, "ms"),
    }


def test_files_that_disagree_on_a_level_drop_it(cache):
    fees, _, _ = dataset.build_fees(
        [_sheet(sha256="hs"), _sheet(sha256="ms"), _sheet(sha256="ms2")], cache
    )
    assert {f["voltage_level"] for f in fees} == {3}


def test_coverage_counts_the_main_operators():
    sheets = [
        _sheet(rlm_levels="3", slp="0"),
        _sheet(number="SNB940437318166", rlm_levels="0", slp="1"),
    ]
    assert dataset.coverage(POSTCODES, sheets) == [
        {
            "year": "2026",
            "carrier": "electricity",
            "customer_group": "rlm",
            "operators": 1,
            "zip_codes": 1,
            "zip_code_share": 0.5,
        },
        {
            "year": "2026",
            "carrier": "electricity",
            "customer_group": "slp",
            "operators": 1,
            "zip_codes": 1,
            "zip_code_share": 0.5,
        },
        {
            "year": "2026",
            "carrier": "electricity",
            "customer_group": "controllable",
            "operators": 0,
            "zip_codes": 0,
            "zip_code_share": 0.0,
        },
    ]


def test_ranking_states_the_sheet():
    operators = [
        {
            "operator_mastr_number": "SNB940437318166",
            "name": "NEW Netz GmbH",
            "main_zip_codes": "2",
            "main_zip_code_share": "0.2",
        },
        {
            "operator_mastr_number": "SNB916123648602",
            "name": "Netze Duisburg GmbH",
            "main_zip_codes": "3",
            "main_zip_code_share": "0.3",
        },
    ]
    rows = dataset.ranking(operators, [_sheet(rlm_levels="5", slp="1")], 2026, top=2)
    assert [r["operator"] for r in rows] == ["Netze Duisburg GmbH", "NEW Netz GmbH"]
    assert [r["status"] for r in rows] == [
        "RLM: 5 voltage levels, SLP",
        "no sheet listed",
    ]
    assert rows[1]["cumulative"] == pytest.approx(0.5)


def test_ranking_adds_up_the_files_of_a_year():
    operators = [
        {
            "operator_mastr_number": "SNB916123648602",
            "name": "Netze Duisburg GmbH",
            "main_zip_codes": "3",
            "main_zip_code_share": "0.3",
        }
    ]
    files = [
        _sheet(rlm_levels="1", slp="0"),
        _sheet(sha256="ns", rlm_levels="1", slp="1"),
    ]
    rows = dataset.ranking(operators, files, 2026, top=1)
    assert rows[0]["status"] == "RLM: 2 voltage levels, SLP"


@pytest.mark.parametrize(
    ("text", "error"),
    [
        ("Preisblatt 2026, gültig ab 01.01.2026", ""),
        ("Preisblatt gültig ab 1. Januar 2026, § 14a seit 01.01.2024", ""),
        ("Preisblatt 2026, Übergang bis 01.01.2029", ""),
        ("Preisblatt 2025", "the sheet does not name the year 2026"),
        (
            "gültig ab 01.01.2027, ersetzt das Preisblatt 2026",
            "valid from 1 January 2027",
        ),
        ("   ", "no text"),
    ],
)
def test_check_text(text, error):
    found = dataset.check_text(text, "2026")
    assert (error in found and bool(found)) if error else found == ""


def test_a_missing_file_keeps_the_fees_of_the_last_build(cache):
    fees, _, _ = dataset.build_fees([_sheet()], cache)
    previous = [{k: str(v) for k, v in fee.items()} for fee in fees]
    (cache / "abc.pdf").unlink()
    again, sheets, _ = dataset.build_fees(
        [{**_sheet(), "rlm_levels": "3", "slp": "0"}], cache, previous
    )
    assert again == previous
    assert (sheets[0]["rlm_levels"], sheets[0]["slp"]) == ("3", "0")


def test_a_damaged_file_is_not_read(tmp_path):
    content = b"%PDF price sheet"
    sha256 = hashlib.sha256(content).hexdigest()
    (tmp_path / f"{sha256}.pdf").write_bytes(content)
    assert dataset.read_cached(tmp_path, sha256) == content
    (tmp_path / f"{sha256}.pdf").write_bytes(content[:5])
    assert dataset.read_cached(tmp_path, sha256) is None
    assert dataset.read_cached(tmp_path, "0" * 64) is None


def test_fees_name_their_carrier(cache):
    fees, sheets, _ = dataset.build_fees([_sheet()], cache)
    assert {f["carrier"] for f in fees} == {"electricity"}
    assert sheets[0]["carrier"] == "electricity"
