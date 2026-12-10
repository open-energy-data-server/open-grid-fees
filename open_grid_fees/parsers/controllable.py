# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Reading the reduced grid fees of controllable consumption devices (§ 14a EnWG).

Heat pumps, wallboxes, storage and air conditioning connected to the low voltage
grid since 2024 get reduced grid fees if the DSO may control them (BNetzA
BK6-22-300 and BK8-22/010-A):

- Modul 1: a flat discount per year (EUR/a) on the grid fee;
- Modul 2: a reduced energy price (ct/kWh) for a device with its own meter.

Both follow from the SLP energy price of the sheet by a formula of the BNetzA, which
checks a reading: the discount of Modul 1 is a provision premium of 80 EUR plus a
stability premium of 20 % of the energy price for 3,750 kWh, both gross, and the
energy price of Modul 2 is the SLP energy price reduced by 60 %. A number near a
mention of the module is read only if it matches the formula, so a sheet whose fees
deviate from it, or without SLP prices, gives no reading.
"""

import re
from dataclasses import dataclass

from open_grid_fees.parsers.common import VAT, is_hypothetical, numbers

FIRST_YEAR = 2024
PROVISION_PREMIUM_EUR_GROSS = 80
STABILITY_SHARE = 0.2
STABILITY_ENERGY_KWH = 3750
MODULE_2_SHARE = 0.4  # the energy price reduced by 60 %
# the DSOs compute with the unrounded energy price and round the result
MODULE_1_TOLERANCE_EUR = 0.04
MODULE_2_TOLERANCE_CT = 0.01
# the prices of a module follow its mention within this many lines
WINDOW = 15

# a mention of Modul 1, 2 or 3, or of the article number of Modul 1 or 2
MODULE = re.compile(r"modul\s*([123])\b|\b1-02-0-01([56])\b", re.I)
# the names of Modul 1 and 2 without the number, e.g. "Pauschale Netzent-"
NAMES = {
    1: re.compile(r"pauschal\w*\s+(netz)?(ent|reduz)", re.I),
    2: re.compile(r"prozentual\w*\s+(netz|arbeitspreis|reduz)", re.I),
}
DAILY = re.compile(r"/\s*tag|je\s+tag|pro\s+tag", re.I)
EUR_PER_KWH = re.compile(r"(€|eur(o)?)\s*/\s*kwh", re.I)


@dataclass(frozen=True)
class ControllablePrices:
    """The reduced fees of a controllable consumption device; None if not read."""

    module_1_discount_eur_per_year: float | None
    module_2_energy_price_ct_per_kwh: float | None


def module_1_discount(energy_price_ct_per_kwh: float) -> float:
    """Returns the net discount of Modul 1 for the SLP energy price of a DSO."""
    stability = STABILITY_SHARE * STABILITY_ENERGY_KWH * energy_price_ct_per_kwh / 100
    return PROVISION_PREMIUM_EUR_GROSS / (1 + VAT) + stability


def module_2_energy_price(energy_price_ct_per_kwh: float) -> float:
    """Returns the net energy price of Modul 2 for the SLP energy price of a DSO."""
    return MODULE_2_SHARE * energy_price_ct_per_kwh


def candidates(line: str) -> list[float]:
    """Returns the numbers of a line as annual EUR or ct/kWh values, without sign."""
    values = [abs(value) for value in numbers(line)]
    if DAILY.search(line):
        return [round(value * 365, 2) for value in values]
    if EUR_PER_KWH.search(line):
        return [round(value * 100, 4) for value in values]
    return values


def mentions(line: str) -> set[int]:
    """Returns the modules a line mentions, by name or article number."""
    found = {
        int(name) if name else int(article) - 4
        for name, article in MODULE.findall(line)
    }
    return found | {module for module, name in NAMES.items() if name.search(line)}


def find(lines: list[str], module: int, expected: float, tolerance: float) -> set:
    """Returns the numbers near a mention of the module that match the expected
    value."""
    found = set()
    for i, line in enumerate(lines):
        if module not in mentions(line) or is_hypothetical(lines, i):
            continue
        for j in range(i, min(i + WINDOW, len(lines))):
            if j > i and mentions(lines[j]) - {module}:
                break  # the text of another module begins
            for value in candidates(lines[j]):
                if abs(value - expected) <= tolerance:
                    found.add(round(value, 4))  # as printed, without float noise
    return found


def parse_controllable_prices(
    sheet_text: str, slp_energy_price_ct_per_kwh: float | None, year: int
) -> ControllablePrices | None:
    """Returns the fees of Modul 1 and 2 of a price sheet, or None if none are
    found. A module with different matching values is not read."""
    if slp_energy_price_ct_per_kwh is None or year < FIRST_YEAR:
        return None
    lines = sheet_text.splitlines()
    module_1 = find(
        lines,
        1,
        module_1_discount(slp_energy_price_ct_per_kwh),
        MODULE_1_TOLERANCE_EUR,
    )
    module_2 = find(
        lines,
        2,
        module_2_energy_price(slp_energy_price_ct_per_kwh),
        MODULE_2_TOLERANCE_CT,
    )
    reading = ControllablePrices(
        module_1.pop() if len(module_1) == 1 else None,
        module_2.pop() if len(module_2) == 1 else None,
    )
    if reading == ControllablePrices(None, None):
        return None
    return reading
