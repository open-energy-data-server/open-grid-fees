# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Reading the time-variable grid fees of controllable devices (§ 14a EnWG, Modul 3).

Since 1 April 2025, a controllable consumption device with a smart meter may combine
Modul 1 with Modul 3: three energy prices by time of day (BNetzA BK8-22/010-A, BDEW
Anwendungshilfe Modul 3):

- the standard tariff (ST): the SLP energy price;
- the high tariff (HT): above the ST, at most twice the ST;
- the low tariff (NT): 10 to 40 % of the ST.

These bounds check a reading. Two parsers look for the HT and the NT near a mention
of Modul 3:

- labels: a line naming the tariff, e.g. "Hochlasttarifstufe 13,98" or the article
  number 1-02-0-017 (HT) or 1-02-0-018 (NT), with its prices on the line or close by;
- rows: a row with a price in the bounds of the HT and one in those of the NT, below
  a header naming both, e.g. "Standardtarif Hochlasttarif Niedrigtarif". The row
  holds the ST, or only prices of the tariffs, so that a row of another table below
  the same header is not read.

Gross prices, the net price plus 19 % VAT, are ignored. A reading needs both
prices, each found once: the NT alone may be the energy price of Modul 2, which is
40 % of the ST as well.
"""

import re
from dataclasses import dataclass

from open_grid_fees.parsers.common import is_gross, is_hypothetical
from open_grid_fees.parsers.controllable import candidates

FIRST_YEAR = 2025
LOW_SHARES = (0.1, 0.4)
HIGH_SHARES = (1.0, 2.0)
# prices are printed with two decimals
ROUNDING = 0.005
# the prices of Modul 3 follow its mention within this many lines
CONTEXT_LINES = 40
# a header names the tariffs at most this many lines above their row of prices
HEADER_LINES = 8

CONTEXT = re.compile(r"modul\s*3\b|zeitvariabl|\b1-02-0-01[78]\b", re.I)
LABELS = {
    "high": re.compile(r"hochlast|hochtarif|haupttarif|\bHT\b|\b1-02-0-017\b", re.I),
    "low": re.compile(
        r"niedriglast|niedrig(st)?tarif|niedertarif|niederlast|nebentarif|\bNT\b"
        r"|\b1-02-0-018\b",
        re.I,
    ),
}


@dataclass(frozen=True)
class Module3Prices:
    """The high and low energy prices of Modul 3 in ct/kWh, net."""

    high_ct_per_kwh: float
    low_ct_per_kwh: float

    def is_plausible(self, standard_ct_per_kwh: float) -> bool:
        return in_bounds("high", self.high_ct_per_kwh, standard_ct_per_kwh) and (
            in_bounds("low", self.low_ct_per_kwh, standard_ct_per_kwh)
        )


def in_bounds(level: str, price: float, standard: float) -> bool:
    """Tells whether a price lies within the bounds of its tariff."""
    low, high = LOW_SHARES if level == "low" else HIGH_SHARES
    if level == "high":
        # above the standard tariff
        return low * standard + ROUNDING < price <= high * standard + ROUNDING
    return low * standard - ROUNDING <= price <= high * standard + ROUNDING


def net_prices(values: list[float], level: str, standard: float) -> set[float]:
    """Returns the values within the bounds of the tariff that are not the gross
    price of another value."""
    return {
        value
        for value in values
        if in_bounds(level, value, standard)
        and not any(is_gross(other, value) for other in values if other != value)
    }


def in_context(lines: list[str]) -> list[bool]:
    """Tells for each line whether it follows a mention of Modul 3 closely."""
    flags, last = [], None
    for i, line in enumerate(lines):
        if CONTEXT.search(line):
            last = i
        flags.append(last is not None and i - last <= CONTEXT_LINES)
    return flags


def tariff_prices(values: list[float], standard: float) -> dict[str, set[float]]:
    """Returns the high and low prices of a line that holds the standard tariff, or
    only prices of the tariffs and their gross prices; for other lines, e.g. a row
    of another table, none."""
    found = {level: net_prices(values, level, standard) for level in LABELS}
    prices = found["high"] | found["low"]
    with_standard = any(abs(value - standard) < ROUNDING for value in values)
    only_prices = all(
        value in prices or any(is_gross(price, value) for price in prices)
        for value in values
    )
    return found if with_standard or only_prices else {"high": set(), "low": set()}


def parse_labels(lines: list[str], standard: float) -> dict[str, set[float]]:
    """Reads the prices of lines naming their tariff, on the line itself or, if it
    has none, on lines of tariff prices within two lines around it."""
    found = {"high": set(), "low": set()}
    context = in_context(lines)
    for i, line in enumerate(lines):
        if not context[i] or is_hypothetical(lines, i):
            continue
        for level, label in LABELS.items():
            if not label.search(line):
                continue
            prices = net_prices(candidates(line), level, standard)
            if not prices:
                for k in range(max(0, i - 2), min(i + 3, len(lines))):
                    prices |= tariff_prices(candidates(lines[k]), standard)[level]
            found[level] |= prices
    return found


def parse_rows(lines: list[str], standard: float) -> dict[str, set[float]]:
    """Reads rows of tariff prices with a high and a low price, below a header
    naming the high and the low tariff."""
    found = {"high": set(), "low": set()}
    context = in_context(lines)
    for i, line in enumerate(lines):
        if not context[i] or is_hypothetical(lines, i):
            continue
        header = "\n".join(lines[max(0, i - HEADER_LINES) : i])
        if not all(label.search(header) for label in LABELS.values()):
            continue
        prices = tariff_prices(candidates(line), standard)
        if prices["high"] and prices["low"]:
            for level in found:
                found[level] |= prices[level]
    return found


def parse_module_3_prices(
    sheet_text: str, slp_energy_price_ct_per_kwh: float | None, year: int
) -> Module3Prices | None:
    """Returns the high and low energy prices of Modul 3, or None if they are not
    found, or a tariff has several prices."""
    if slp_energy_price_ct_per_kwh is None or year < FIRST_YEAR:
        return None
    lines = sheet_text.splitlines()
    found = {"high": set(), "low": set()}
    for parser in (parse_labels, parse_rows):
        for level, prices in parser(lines, slp_energy_price_ct_per_kwh).items():
            found[level] |= prices
    if len(found["high"]) != 1 or len(found["low"]) != 1:
        return None
    reading = Module3Prices(found["high"].pop(), found["low"].pop())
    return reading if reading.is_plausible(slp_energy_price_ct_per_kwh) else None
