# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later

import shutil
from pathlib import Path

import pytest
from open_grid_fees import cli, dataset
from open_grid_fees.tables import read_csv, write_csv

from tests.sheets import ROWS_WRAPPED

ROOT = Path(__file__).parents[1]


def read_by_name(cache_dir, name):
    path = cache_dir / f"{name}.pdf"
    return path.read_bytes() if path.exists() else None


def test_check_validates_the_repository_sources():
    assert cli.main(["--root", str(ROOT), "check"]) == 0


def test_check_reports_invalid_sources(tmp_path):
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources" / "price_sheets.yml").write_text("- name: X\n")
    assert cli.main(["--root", str(tmp_path), "check"]) == 1


def test_mastr_refuses_an_http_url(tmp_path):
    with pytest.raises(SystemExit, match="https"):
        cli.main(
            ["--root", str(tmp_path), "mastr", "--export", "http://example.org/x.zip"]
        )


def test_build_and_ranking(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(dataset, "pdf_text", lambda content: content.decode())
    # the test files are named by a short name instead of their hash
    monkeypatch.setattr(dataset, "read_cached", read_by_name)
    shutil.copytree(ROOT / "sources", tmp_path / "sources")
    (tmp_path / "cache").mkdir()
    (tmp_path / "cache" / "abc.pdf").write_text(
        "Gültig ab 1. Januar 2026" + ROWS_WRAPPED
    )
    write_csv(
        tmp_path / "data" / "price_sheets.csv",
        [
            "operator_mastr_number",
            "operator_name",
            "year",
            "url",
            "sha256",
            "fetched_at",
            "fetch_error",
            "rlm_levels",
            "slp",
            "read_error",
        ],
        [
            {
                "operator_mastr_number": "SNB916123648602",
                "operator_name": "Netze Duisburg GmbH",
                "year": "2026",
                "url": "https://x/2026.pdf",
                "sha256": "abc",
                "fetched_at": "",
                "fetch_error": "",
                "rlm_levels": "",
                "slp": "",
                "read_error": "",
            }
        ],
    )
    write_csv(
        tmp_path / "data" / "operators.csv",
        ["operator_mastr_number", "name", "main_zip_codes", "main_zip_code_share"],
        [
            {
                "operator_mastr_number": "SNB916123648602",
                "name": "Netze Duisburg GmbH",
                "main_zip_codes": "1",
                "main_zip_code_share": "1.0",
            }
        ],
    )
    write_csv(
        tmp_path / "data" / "postcode_operators.csv",
        ["zip_code", "operator_mastr_number", "units", "share", "main_operator"],
        [
            {
                "zip_code": "47051",
                "operator_mastr_number": "SNB916123648602",
                "units": "2",
                "share": "1.0",
                "main_operator": "1",
            }
        ],
    )
    root = ["--root", str(tmp_path)]
    assert cli.main([*root, "build"]) == 0
    assert len(read_csv(tmp_path / "data" / "grid_fees.csv")) == 12
    assert read_csv(tmp_path / "data" / "coverage.csv")[0]["zip_code_share"] == "1.0"

    assert cli.main([*root, "ranking", "--year", "2026", "--top", "1"]) == 0
    assert (
        "| 1 | Netze Duisburg GmbH | SNB916123648602 | 1 | 100.0 % |"
        in capsys.readouterr().out
    )


def test_import_adds_a_listed_sheet(tmp_path):
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources" / "price_sheets.yml").write_text(
        "- mastr_number: SNB916123648602\n  name: Netz X\n  manual: true\n"
        "  price_sheets:\n    2026: https://x/2026.pdf\n"
    )
    pdf = tmp_path / "download.pdf"
    pdf.write_bytes(b"%PDF-1.7 sheet")
    assert (
        cli.main(["--root", str(tmp_path), "import", "https://x/2026.pdf", str(pdf)])
        == 0
    )
    (row,) = read_csv(tmp_path / "data" / "price_sheets.csv")
    assert row["year"] == "2026" and row["sha256"] and row["fetch_error"] == ""
    assert (tmp_path / "cache" / f"{row['sha256']}.pdf").exists()


def test_import_refuses_an_unlisted_url(tmp_path):
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources" / "price_sheets.yml").write_text("[]\n")
    pdf = tmp_path / "download.pdf"
    pdf.write_bytes(b"%PDF-1.7 sheet")
    with pytest.raises(SystemExit, match="not listed"):
        cli.main(["--root", str(tmp_path), "import", "https://x/2026.pdf", str(pdf)])
