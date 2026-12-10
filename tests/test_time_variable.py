# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
import pytest
from open_grid_fees.parsers.time_variable import Module3Prices, parse_module_3_prices

from tests.sheets import (
    MODULE_3_ARTICLE_IDS,
    MODULE_3_COLUMNS,
    MODULE_3_LABELS,
    MODULE_3_WITHOUT_STANDARD,
)


@pytest.mark.parametrize(
    ("text", "standard", "expected"),
    [
        (MODULE_3_LABELS, 9.32, Module3Prices(13.98, 2.42)),
        (MODULE_3_COLUMNS, 6.31, Module3Prices(12.62, 0.69)),
        (MODULE_3_ARTICLE_IDS, 7.46, Module3Prices(13.94, 2.61)),
        (MODULE_3_WITHOUT_STANDARD, 6.72, Module3Prices(7.93, 2.69)),
    ],
)
def test_modul_3_of_real_sheets(text, standard, expected):
    assert parse_module_3_prices(text, standard, 2026) == expected


def test_the_price_of_modul_2_alone_is_no_low_tariff():
    # without the row of Modul 3, only the Modul 2 price lies in the bounds of the NT
    text = MODULE_3_WITHOUT_STANDARD.strip().rsplit("\n", 1)[0]
    assert parse_module_3_prices(text, 6.72, 2026) is None


def test_prices_outside_the_bounds_are_not_read():
    # an NT above 40 % and an HT above twice the standard tariff
    text = "Modul 3\nHochlasttarifstufe 19,00\nNiedriglasttarifstufe 4,00"
    assert parse_module_3_prices(text, 9.32, 2026) is None


def test_a_row_of_another_table_below_the_header_is_not_read():
    text = (
        "Modul 3 Hochtarif Niedertarif\n"
        "Umspannung Mittel-/Niederspannung 17,34 7,72 146,96 2,53"
    )
    assert parse_module_3_prices(text, 8.9, 2026) is None


def test_no_modul_3_before_2025_or_without_slp_prices():
    assert parse_module_3_prices(MODULE_3_LABELS, 9.32, 2024) is None
    assert parse_module_3_prices(MODULE_3_LABELS, None, 2026) is None
