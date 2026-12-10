# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later

import pytest
from open_grid_fees.parsers.slp import (
    CONSUMPTION_BAND,
    SlpPrices,
    is_gross,
    parse_slp_prices,
)

from tests.sheets import (
    SLP_ANNUAL_BASE_PRICE,
    SLP_ARTICLE_IDS,
    SLP_ARTICLE_IDS_DAILY,
    SLP_BASE_AMOUNT,
    SLP_CONSUMPTION_BANDS,
    SLP_ENERGY_FIRST,
    SLP_ENERGY_ROW_FIRST,
    SLP_NET_AND_GROSS,
    SLP_NET_AND_GROSS_ROWS,
    SLP_NO_BASE_PRICE,
    SLP_PER_VOLTAGE_LEVEL,
    SLP_ROWS,
    SLP_ROWS_PRICES_BELOW,
    SLP_SPECIAL_ROWS_FIRST,
    SLP_WRAPPED_LABEL,
)


@pytest.mark.parametrize(
    "text, expected",
    [
        (SLP_NET_AND_GROSS, SlpPrices(41.65, 9.32)),
        (SLP_ENERGY_FIRST, SlpPrices(60.00, 5.21)),
        (SLP_SPECIAL_ROWS_FIRST, SlpPrices(65.70, 5.87)),
        (SLP_WRAPPED_LABEL, SlpPrices(80.00, 7.21)),
        (SLP_ROWS, SlpPrices(75.00, 4.29)),
        (SLP_ROWS_PRICES_BELOW, SlpPrices(90.00, 7.30)),
        (SLP_BASE_AMOUNT, SlpPrices(95.00, 5.96)),
        (SLP_ANNUAL_BASE_PRICE, SlpPrices(30.00, 8.47)),
        (SLP_ENERGY_ROW_FIRST, SlpPrices(80.30, 9.02)),
        (SLP_NET_AND_GROSS_ROWS, SlpPrices(87.60, 5.56)),
        (SLP_ARTICLE_IDS, SlpPrices(33.36, 7.46)),
        (SLP_ARTICLE_IDS_DAILY, SlpPrices(102.00, 3.20)),
    ],
    ids=[
        "net_and_gross",
        "energy_first",
        "special_rows_first",
        "wrapped_label",
        "rows",
        "rows_prices_below",
        "base_amount",
        "annual_base_price",
        "energy_row_first",
        "net_and_gross_rows",
        "article_ids",
        "article_ids_daily",
    ],
)
def test_parse_slp_prices(text, expected):
    assert parse_slp_prices(text) == expected


def test_gross_prices_must_include_vat():
    text = SLP_NET_AND_GROSS.replace("49,56", "52,00")
    assert parse_slp_prices(text) is None


def test_missing_base_price():
    assert parse_slp_prices(SLP_NO_BASE_PRICE) is None


def test_empty_cells_after_the_prices():
    text = SLP_SPECIAL_ROWS_FIRST.replace("65,70 78,18\n", "65,70 78,18 - -\n")
    assert text != SLP_SPECIAL_ROWS_FIRST
    assert parse_slp_prices(text) == SlpPrices(65.70, 5.87)


def test_net_and_gross_of_one_column():
    text = SLP_NO_BASE_PRICE.replace("-         -", "           ")
    assert parse_slp_prices(text) is None


def test_special_tariffs_only():
    text = SLP_SPECIAL_ROWS_FIRST.rsplit("\n", 2)[0]  # without the standard row
    assert parse_slp_prices(text) is None


def test_implausible_prices():
    # the energy price per kWh in EUR, read without its unit
    text = """
                     Grundpreis   Arbeitspreis
    Niederspannung      75,00        0,0729
"""
    assert parse_slp_prices(text) is None


def test_parsers_disagree():
    assert parse_slp_prices(SLP_ARTICLE_IDS + SLP_NET_AND_GROSS) is None


@pytest.mark.parametrize(
    "net, gross, expected",
    [
        (73.00, 86.87, True),
        (6.31, 7.51, True),
        (41.65, 49.56, True),
        (6.31, 7.60, False),
    ],
)
def test_is_gross(net, gross, expected):
    assert is_gross(net, gross) is expected


def test_prices_graded_by_consumption_are_no_standard_tariff():
    assert parse_slp_prices(SLP_CONSUMPTION_BANDS) is None


def test_prices_per_voltage_level_are_ambiguous():
    assert parse_slp_prices(SLP_PER_VOLTAGE_LEVEL) is None


@pytest.mark.parametrize(
    "text, band",
    [("0 2.000", True), ("2.001 - 10.000 kWh", True), ("2026", False), ("10", False)],
)
def test_consumption_band(text, band):
    assert bool(CONSUMPTION_BAND.fullmatch(text)) is band
