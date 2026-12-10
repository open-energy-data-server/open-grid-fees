# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later

import pytest
from open_grid_fees.parsers.common import numbers, voltage_level
from open_grid_fees.parsers.rlm import RlmPrices, parse_rlm_prices

from tests.sheets import (
    ARTICLE_IDS,
    ARTICLE_IDS_DAILY,
    ARTICLE_IDS_UNIT_FIRST,
    BANDS,
    BANDS_DAILY,
    DAILY_POWER_PRICES,
    HYPOTHETICAL_TABLE,
    INCLUDING_TRANSFORMATION,
    LABEL_CUT_AND_MINUS,
    LABEL_EINSCHL_CUT,
    LABEL_OVERLAPS_PRICES,
    LABEL_SLASH_ABOVE,
    LABEL_SLASH_BELOW,
    LABELS_AROUND_ROWS,
    LABELS_BELOW,
    NET_AND_GROSS,
    NET_AND_GROSS_TABLES,
    ROW_OF_DASHES,
    ROWS_WRAPPED,
    TRANSPOSED,
)


@pytest.mark.parametrize(
    "label, level",
    [
        ("Hochspannungsnetz", 3),
        ("HS/MS", 4),
        ("MS/NS", 6),
        ("HöS/HS", 2),
        ("Umspannung Höchst-/Hochspannung", 2),
        ("Hochspannung (HSP)", 3),
        ("(MSP/NSP)", 6),
        # the labels of two rows read together
        ("Mittelspannung Niederspannung", None),
        ("Mittel-/Niederspannung", 6),
        ("Umspannung Hoch-/Mittelspannung", 4),
        ("Umspannung zur Mittelspannung", 4),
        ("Umspannung in MS", 4),
        ("Mittelspannungsnetz (M)", 5),
        ("Umspannung Mittel-/ Niederspannung", 6),
        ("Umspannung (MN)", 6),
        ("Umspannung (MSP/NSP)", 6),
        ("Umspannung Mittel-/Niederspan- nung", 6),
        ("Mittelspannung einschl. Umspannung", 6),
        ("Niederspannung (NS)", 7),
        ("Umspannung", None),
        ("Leistungspreis", None),
    ],
)
def test_voltage_level(label, level):
    assert voltage_level(label) == level


def test_numbers_join_a_split_last_digit():
    # SWKiel 2012: the text extraction splits 14,14 into "14,1 4"
    line = (
        "Umspannung (HSP/MSP)    2,73 /€ kW/a      0,66 Cent/kWh        14,1 4 /€ kW/a"
    )
    assert numbers(line) == [2.73, 0.66, 14.14]


def test_consistency_check():
    # Netze ODR 2026, Mittelspannungsnetz: 195.26 and 195.45 EUR/kW at 2,500 h
    assert RlmPrices(15.26, 7.20, 151.45, 1.76).is_consistent()
    # power and energy price swapped
    assert not RlmPrices(7.20, 15.26, 1.76, 151.45).is_consistent()
    # a monthly instead of the annual power price
    assert not RlmPrices(15.26, 7.20, 25.24, 1.76).is_consistent()


@pytest.mark.parametrize(
    "sheet, expected",
    [
        (
            ROWS_WRAPPED,
            {
                3: RlmPrices(5.13, 5.21, 134.04, 0.05),
                4: RlmPrices(10.11, 5.79, 134.23, 0.82),
                5: RlmPrices(10.96, 6.46, 134.52, 1.52),
            },
        ),
        (
            NET_AND_GROSS,
            {
                5: RlmPrices(32.88, 3.11, 89.31, 0.86),
                6: RlmPrices(39.25, 5.76, 178.20, 0.21),
                7: RlmPrices(72.54, 5.16, 137.33, 2.57),
            },
        ),
        (DAILY_POWER_PRICES, {3: RlmPrices(5.58, 4.94, 117.09, 0.48)}),
        (ARTICLE_IDS, {3: RlmPrices(17.30, 4.80, 129.15, 0.32)}),
        (
            BANDS,
            {
                5: RlmPrices(26.66, 5.22, 143.72, 0.53),
                6: RlmPrices(27.87, 6.14, 161.21, 0.81),
            },
        ),
        (TRANSPOSED, {4: RlmPrices(8.40, 4.48, 101.41, 0.76)}),
        (
            INCLUDING_TRANSFORMATION,
            {
                4: RlmPrices(14.92, 4.12, 105.36, 0.50),
                5: RlmPrices(16.80, 4.63, 118.34, 0.57),
                6: RlmPrices(18.36, 5.05, 129.16, 0.62),
                7: RlmPrices(30.46, 5.70, 140.53, 1.29),
            },
        ),
        (ARTICLE_IDS_DAILY, {5: RlmPrices(11.49, 3.10, 67.24, 0.87)}),
        (
            LABEL_OVERLAPS_PRICES,
            {
                4: RlmPrices(13.31, 4.24, 107.78, 0.46),
                5: RlmPrices(15.38, 4.97, 118.71, 0.84),
            },
        ),
        (ARTICLE_IDS_UNIT_FIRST, {3: RlmPrices(13.05, 3.97, 104.97, 0.29)}),
        (
            # labels below their rows: "Mittelspannung" belongs to 21,41, not 23,09
            LABELS_BELOW,
            {
                3: RlmPrices(12.34, 3.17, 79.01, 0.51),
                4: RlmPrices(14.67, 3.58, 87.15, 0.68),
                5: RlmPrices(21.41, 4.56, 103.84, 1.26),
                6: RlmPrices(23.09, 5.82, 143.67, 1.00),
                7: RlmPrices(33.36, 7.40, 172.43, 1.84),
            },
        ),
        (
            BANDS_DAILY,
            {
                2: RlmPrices(17.18, 2.81, 76.70, 0.43),
                3: RlmPrices(24.11, 2.79, 66.99, 1.07),
                4: RlmPrices(28.15, 1.92, 31.77, 1.78),
                5: RlmPrices(31.30, 3.15, 45.13, 2.59),
                6: RlmPrices(22.95, 6.30, 121.42, 2.36),
                7: RlmPrices(32.91, 7.04, 53.56, 6.22),
            },
        ),
        (
            LABELS_AROUND_ROWS,
            {
                3: RlmPrices(2.55, 0.83, 22.27, 0.04),
                4: RlmPrices(12.29, 2.06, 58.55, 0.21),
                5: RlmPrices(21.52, 3.54, 94.41, 0.61),
                6: RlmPrices(47.97, 5.42, 143.96, 1.58),
                7: RlmPrices(94.14, 7.60, 188.67, 3.82),
            },
        ),
        (
            HYPOTHETICAL_TABLE,
            {
                3: RlmPrices(16.51, 5.27, 141.51, 0.27),
                4: RlmPrices(17.19, 5.49, 147.36, 0.28),
                5: RlmPrices(16.61, 6.32, 148.05, 1.06),
                6: RlmPrices(16.52, 6.26, 146.49, 1.06),
                7: RlmPrices(18.64, 7.49, 171.87, 1.36),
            },
        ),
    ],
    ids=[
        "rows_wrapped",
        "net_and_gross",
        "daily",
        "article_ids",
        "bands",
        "transposed",
        "including_transformation",
        "article_ids_daily",
        "label_overlaps_prices",
        "article_ids_unit_first",
        "labels_below",
        "bands_daily",
        "labels_around_rows",
        "hypothetical_table",
    ],
)
def test_parse_rlm_prices(sheet, expected):
    assert parse_rlm_prices(sheet) == expected


def test_inconsistent_rows_are_dropped():
    sheet = "  Mittelspannung  10,96  6,46  13,45  1,52\n"
    assert parse_rlm_prices(sheet) == {}


def test_levels_with_the_same_prices_are_dropped():
    sheet = (
        "  Mittelspannung  10,96  6,46  134,52  1,52\n"
        "  Niederspannung  10,96  6,46  134,52  1,52\n"
    )
    assert parse_rlm_prices(sheet) == {}


def test_prices_in_other_units_are_not_consistent():
    # EUR/kW per day and EUR/kWh: within the tolerance, but no annual prices
    assert not RlmPrices(0.0267, 0.0264, 0.1788, 0.0042).is_consistent()


def test_a_level_with_different_prices_is_dropped():
    # two tables whose rows are both labelled as the same level
    table = "Hochspannungsnetz           16,51      5,27       141,51     0,27"
    other = table.replace("16,51      5,27", "17,51      5,23")  # also consistent
    assert 3 in parse_rlm_prices(table)
    assert 3 not in parse_rlm_prices(table + "\n" * 7 + other)


@pytest.mark.parametrize(
    ("sheet", "expected"),
    [
        (
            LABEL_SLASH_ABOVE,
            {
                6: RlmPrices(12.77, 6.75, 135.38, 1.84),
                7: RlmPrices(16.92, 7.71, 136.38, 2.94),
            },
        ),
        (
            LABEL_CUT_AND_MINUS,
            {
                6: RlmPrices(13.67, 6.07, 132.15, 1.33),
                7: RlmPrices(15.46, 6.98, 107.40, 3.30),
            },
        ),
        (
            LABEL_SLASH_BELOW,
            {
                2: RlmPrices(17.18, 2.81, 76.70, 0.43),
                3: RlmPrices(17.72, 4.00, 117.67, 0.01),
                4: RlmPrices(21.31, 4.48, 129.98, 0.14),
                5: RlmPrices(24.82, 5.52, 145.25, 0.70),
            },
        ),
        (
            LABEL_EINSCHL_CUT,
            {
                6: RlmPrices(18.36, 5.05, 129.16, 0.62),
                7: RlmPrices(30.46, 5.70, 140.53, 1.29),
            },
        ),
        (
            ROW_OF_DASHES,
            {
                4: RlmPrices(5.52, 1.46, 36.66, 0.21),
                5: RlmPrices(7.97, 2.01, 49.62, 0.34),
            },
        ),
        (
            NET_AND_GROSS_TABLES,
            {
                4: RlmPrices(24.89, 4.84, 140.11, 0.23),
                5: RlmPrices(29.98, 4.75, 119.30, 1.17),
                6: RlmPrices(30.66, 5.01, 120.38, 1.43),
                7: RlmPrices(30.56, 5.14, 111.73, 1.90),
            },
        ),
    ],
    ids=[
        "slash_above",
        "cut_and_minus",
        "slash_below",
        "einschl_cut",
        "row_of_dashes",
        "net_and_gross_tables",
    ],
)
def test_labels_of_second_tables(sheet, expected):
    assert parse_rlm_prices(sheet) == expected
