# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
import pytest
from open_grid_fees.parsers.controllable import (
    ControllablePrices,
    module_1_discount,
    module_2_energy_price,
    parse_controllable_prices,
)

from tests.sheets import (
    MODULE_1_UNNAMED,
    MODULES_14A_ARTICLE_IDS,
    MODULES_14A_DEVIATING,
    MODULES_14A_TABLE,
)


def test_the_formula_of_the_bnetza():
    # 80 EUR gross + 20 % of 3,750 kWh at 5,96 ct/kWh, as in the sheet of N-ERGIE
    assert module_1_discount(5.96) == pytest.approx(111.93, abs=0.01)
    assert module_2_energy_price(5.96) == pytest.approx(2.38, abs=0.01)


@pytest.mark.parametrize(
    ("text", "energy_price", "expected"),
    [
        (MODULES_14A_TABLE, 5.96, ControllablePrices(111.93, 2.38)),
        # -0,24994521 EUR/day and 0,0128 EUR/kWh
        (MODULES_14A_ARTICLE_IDS, 3.20, ControllablePrices(91.23, 1.28)),
        (MODULE_1_UNNAMED, 5.65, ControllablePrices(109.61, None)),
        # the discount deviates from the formula and is not read
        (MODULES_14A_DEVIATING, 6.39, ControllablePrices(None, 2.56)),
    ],
)
def test_modules_of_real_sheets(text, energy_price, expected):
    assert parse_controllable_prices(text, energy_price, 2026) == expected


def test_no_modules_without_slp_prices_or_before_2024():
    assert parse_controllable_prices(MODULES_14A_TABLE, None, 2026) is None
    assert parse_controllable_prices(MODULES_14A_TABLE, 5.96, 2023) is None


def test_a_number_matching_by_chance_far_from_a_module_is_not_read():
    text = "Modul 1\n" + "\n" * 20 + "Sonstiges 111,93"
    assert parse_controllable_prices(text, 5.96, 2026) is None


def test_the_text_of_another_module_ends_the_search():
    text = "Modul 1 (pauschal)\nModul 2\nSteuerbare Verbrauchseinrichtung 111,93"
    assert parse_controllable_prices(text, 5.96, 2026) is None


def test_a_price_with_three_decimals_is_kept():
    # SWE Netz 2025: 40 % of 7,57 ct/kWh, printed with three decimals
    text = "Modul 2                           3,028       Arbeitspreis in ct/kWh"
    assert parse_controllable_prices(text, 7.57, 2025) == ControllablePrices(
        None, 3.028
    )
