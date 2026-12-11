# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later

from pathlib import Path

import pytest
import yaml
from open_grid_fees.sources import PriceSheet, SourceError, load_price_sheets

SOURCES = Path(__file__).parents[1] / "sources" / "price_sheets.yml"


def _write(tmp_path, content: str) -> Path:
    path = tmp_path / "price_sheets.yml"
    path.write_text(content, encoding="utf-8")
    return path


def test_load_price_sheets(tmp_path):
    path = _write(
        tmp_path,
        """
- mastr_number: SNB916123648602
  name: Netze Duisburg GmbH
  price_sheets:
    2025: https://example.org/2025.pdf
    2026: https://example.org/2026.pdf
""",
    )
    assert load_price_sheets(path) == [
        PriceSheet(
            "SNB916123648602",
            "Netze Duisburg GmbH",
            2025,
            "https://example.org/2025.pdf",
        ),
        PriceSheet(
            "SNB916123648602",
            "Netze Duisburg GmbH",
            2026,
            "https://example.org/2026.pdf",
        ),
    ]


def test_a_year_may_list_several_files(tmp_path):
    path = _write(
        tmp_path,
        """
- mastr_number: SNB916123648602
  name: Netze Duisburg GmbH
  price_sheets:
    2026:
      - https://example.org/ms-2026.pdf
      - https://example.org/ns-2026.pdf
""",
    )
    assert [s.url for s in load_price_sheets(path)] == [
        "https://example.org/ms-2026.pdf",
        "https://example.org/ns-2026.pdf",
    ]


@pytest.mark.parametrize(
    "entry, message",
    [
        (
            "- mastr_number: SEE916123648602\n  name: X\n  price_sheets: {}",
            "no MaStR number",
        ),
        ("- mastr_number: SNB916123648602\n  name: X", "missing ['price_sheets']"),
        (
            "- mastr_number: SNB916123648602\n  name: X\n  url: y\n  price_sheets: {}",
            "unknown ['url']",
        ),
        (
            "- mastr_number: SNB916123648602\n  name: X\n  price_sheets:\n    26: https://x",
            "no year",
        ),
        (
            "- mastr_number: SNB916123648602\n  name: X\n  price_sheets:\n    2026: http://x",
            "no https URL",
        ),
        (
            "- mastr_number: SNB916123648602\n  name: X\n  price_sheets:\n"
            "    2026: [https://x, https://x]",
            "repeated",
        ),
        (
            "- mastr_number: SNB916123648602\n  name: X\n  price_sheets:\n"
            "    2999: https://x",
            "no year",
        ),
        ("- SNB916123648602", "no DSO with keys"),
        (
            "- mastr_number: SNB916123648602\n  name: X\n  manual: yes please\n"
            "  price_sheets:\n    2026: https://x",
            "manual must be true or false",
        ),
        (
            "- mastr_number: SNB916123648602\n  name: X\n  price_sheets: [https://x]",
            "must map years to URLs",
        ),
    ],
)
def test_invalid_entries_are_named(tmp_path, entry, message):
    with pytest.raises(
        SourceError, match=message.replace("[", r"\[").replace("]", r"\]")
    ):
        load_price_sheets(_write(tmp_path, entry))


def test_duplicate_operator(tmp_path):
    entry = "- mastr_number: SNB916123648602\n  name: X\n  price_sheets: {}\n"
    with pytest.raises(SourceError, match="listed twice"):
        load_price_sheets(_write(tmp_path, entry + entry))


def test_repository_sources_are_valid():
    assert load_price_sheets(SOURCES)


def test_repository_sources_are_sorted_by_name():
    names = [entry["name"].lower() for entry in yaml.safe_load(SOURCES.read_text())]
    assert names == sorted(names)


def test_manual_dsos_are_marked(tmp_path):
    entry = (
        "- mastr_number: SNB916123648602\n  name: X\n  manual: true\n"
        "  price_sheets:\n    2026: https://x/2026.pdf"
    )
    (sheet,) = load_price_sheets(_write(tmp_path, entry))
    assert sheet.manual
