# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later

import pytest
from open_grid_fees import dataset
from open_grid_fees.fetch import SHEET_COLUMNS

from tests.sheets import ROWS_WRAPPED, SLP_NET_AND_GROSS


def _sheet(number="SNB916123648602", year="2026", sha256="abc", rlm_levels="", slp=""):
    return {
        "operator_mastr_number": number,
        "operator_name": "Netze Duisburg GmbH",
        "year": year,
        "url": "https://x/2026.pdf",
        "sha256": sha256,
        "fetched_at": "2026-12-09T10:00:00+00:00",
        "fetch_error": "",
        "rlm_levels": rlm_levels,
        "slp": slp,
        "read_error": "",
    }


VALID = "Gültig ab 1. Januar 2026"


@pytest.fixture
def cache(tmp_path, monkeypatch):
    # the cached test "PDFs" hold the text of the sheet
    monkeypatch.setattr(dataset, "pdf_text", lambda content: content.decode())
    (tmp_path / "abc.pdf").write_text(VALID + ROWS_WRAPPED)
    (tmp_path / "slp.pdf").write_text(VALID + ROWS_WRAPPED + SLP_NET_AND_GROSS)
    (tmp_path / "gas.pdf").write_text("Preisblatt Gas 2026")
    (tmp_path / "old.pdf").write_text("Gültig ab 1. Januar 2023" + ROWS_WRAPPED)
    (tmp_path / "scan.pdf").write_text("  \n")
    return tmp_path


def test_build_fees_writes_one_row_per_price(cache):
    fees, sheets = dataset.build_fees([_sheet()], cache)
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
    fees, sheets = dataset.build_fees(
        [_sheet(sha256="gas"), _sheet(number="SNB940437318166", sha256="")], cache
    )
    assert fees == []
    assert [(s["rlm_levels"], s["slp"]) for s in sheets] == [("0", "0"), ("", "")]
    assert [s["read_error"] for s in sheets] == ["", ""]


def test_sheets_of_another_year_and_scans_are_not_read(cache):
    fees, sheets = dataset.build_fees(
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
    _, sheets = dataset.build_fees([old], cache)
    assert list(sheets[0]) == SHEET_COLUMNS


def test_build_fees_writes_the_slp_prices(cache):
    fees, sheets = dataset.build_fees([_sheet(sha256="slp")], cache)
    assert (sheets[0]["rlm_levels"], sheets[0]["slp"]) == ("3", "1")
    slp = [f for f in fees if f["customer_group"] == "slp"]
    assert [(f["component"], f["unit"], f["value"]) for f in slp] == [
        ("base_price", "EUR/a", 41.65),
        ("energy_price", "ct/kWh", 9.32),
    ]
    assert {(f["voltage_level"], f["utilisation"]) for f in slp} == {("", "")}
    assert fees[-2:] == slp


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


def test_coverage_counts_the_main_operators():
    sheets = [
        _sheet(rlm_levels="3", slp="0"),
        _sheet(number="SNB940437318166", rlm_levels="0", slp="1"),
    ]
    assert dataset.coverage(POSTCODES, sheets) == [
        {
            "year": "2026",
            "customer_group": "rlm",
            "operators": 1,
            "zip_codes": 1,
            "zip_code_share": 0.5,
        },
        {
            "year": "2026",
            "customer_group": "slp",
            "operators": 1,
            "zip_codes": 1,
            "zip_code_share": 0.5,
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
