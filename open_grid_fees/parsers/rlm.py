# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Grid fees for consumers with load profile metering (RLM, "registrierende
Leistungsmessung").

For each voltage level the price sheets state an annual power price (EUR/kW) and an
energy price (ct/kWh), for an annual utilisation time below and from 2,500 h
(§ 16 and Anlage 4 StromNEV). Both price pairs must cost the same at 2,500 h, which
lets every reading be checked.
"""

import logging
import re
from collections.abc import Callable
from dataclasses import dataclass, fields

from open_grid_fees.parsers.common import (
    MAX_LABEL_LENGTH,
    NUMBER,
    VOLTAGE,
    is_gross,
    is_hypothetical,
    label_sides,
    numbers,
    parse_number,
    row_level,
    voltage_level,
)

log = logging.getLogger(__name__)

# annual utilisation time in h at which both price pairs must cost the same
UTILISATION_LIMIT = 2500
# rounding the four prices to 2 decimals moves the costs at 2,500 h by up to ~0.3 EUR/kW
TOLERANCE_EUR_PER_KW = 0.5
TOLERANCE_SHARE = 0.005
# power prices per day (EUR/kW/d) are below this, annual ones above
MAX_DAILY_POWER_PRICE = 2
# the prices of a level follow its heading within this many lines
MAX_BLOCK_LINES = 12


# lower bounds of real prices, far below all known ones: smaller numbers are other
# units (e.g. EUR/kW per day) for which the tolerance above is too wide
MIN_POWER_PRICE_FROM_EUR_PER_KW = 10
MIN_ENERGY_PRICE_BELOW_CT_PER_KWH = 0.5
DAILY = re.compile(r"/\s*\(?\s*kW\s*[*x×/·]?\s*(Tag|d)\b", re.I)
EUR_PER_KWH = re.compile(r"(€|EUR)\s*/\s*kWh", re.I)

# standardised article numbers of the grid fees: 1-01-<voltage level>-<price>
ARTICLE_ID = re.compile(r"\b1-01-([1-7])-00([1-4])\b")
BAND_LOW = re.compile(r"(<|≤|kleiner|bis)\s*2\.?500")
BAND_HIGH = re.compile(r"(>|≥|>=|größer|ab|über)\s*=?\s*2\.?500")


@dataclass(frozen=True)
class RlmPrices:
    """Grid fees of one voltage level for consumers with load profile metering."""

    power_price_below_eur_per_kw: float
    energy_price_below_ct_per_kwh: float
    power_price_from_eur_per_kw: float
    energy_price_from_ct_per_kwh: float

    def is_consistent(self) -> bool:
        """Checks Anlage 4 StromNEV: both price pairs cost the same at 2,500 h, the
        power price rises and the energy price falls from 2,500 h."""
        hours = UTILISATION_LIMIT / 100  # ct/kWh * h -> EUR/kW
        below = (
            self.power_price_below_eur_per_kw
            + self.energy_price_below_ct_per_kwh * hours
        )
        from_limit = (
            self.power_price_from_eur_per_kw + self.energy_price_from_ct_per_kwh * hours
        )
        tolerance = max(TOLERANCE_EUR_PER_KW, TOLERANCE_SHARE * below)
        return (
            self.power_price_from_eur_per_kw >= MIN_POWER_PRICE_FROM_EUR_PER_KW
            and self.energy_price_below_ct_per_kwh >= MIN_ENERGY_PRICE_BELOW_CT_PER_KWH
            and abs(below - from_limit) <= tolerance
            and self.power_price_below_eur_per_kw < self.power_price_from_eur_per_kw
            and self.energy_price_below_ct_per_kwh > self.energy_price_from_ct_per_kwh
        )


def _candidates(values: list[float]) -> list[RlmPrices]:
    """Returns the readings of a row of prices that the sheets use: four columns
    (power, energy, power, energy), gross prices after each net price, or daily
    instead of annual power prices."""
    readings = [RlmPrices(*values[i : i + 4]) for i in range(len(values) - 3)]
    if len(values) >= 8:
        readings.append(RlmPrices(*values[0:8:2]))
    for reading in list(readings):
        if reading.power_price_from_eur_per_kw < MAX_DAILY_POWER_PRICE:
            readings.append(
                RlmPrices(
                    round(reading.power_price_below_eur_per_kw * 365, 2),
                    reading.energy_price_below_ct_per_kwh,
                    round(reading.power_price_from_eur_per_kw * 365, 2),
                    reading.energy_price_from_ct_per_kwh,
                )
            )
    return readings


def parse_article_ids(lines: list[str]) -> dict[int, RlmPrices]:
    """Reads sheets that list each price with its article number, e.g.
    "1-01-5-001 ... Leistungspreis 18,86 €/kW/a" (001/003: power price below/from
    2,500 h, 002/004: energy price). The first number after the article number is
    taken, which is the net price if gross prices follow. Prices per day and in
    EUR/kWh are converted."""
    prices: dict[tuple[int, int], set[float]] = {}
    for i, line in enumerate(lines):
        match = ARTICLE_ID.search(line)
        if not match or is_hypothetical(lines, i):
            continue
        rest = VOLTAGE.sub(" ", line[match.end() :])
        found = list(NUMBER.finditer(rest))
        if found:
            level, position = int(match.group(1)), int(match.group(2))
            value = parse_number(found[0].group())
            # the unit of the first number: before it or up to the next number
            after = rest[found[0].end() : found[1].start() if len(found) > 1 else None]
            unit = rest[: found[0].start()] + after
            if position in (1, 3) and DAILY.search(unit):
                value = round(value * 365, 2)
            elif position in (2, 4) and EUR_PER_KWH.search(unit):
                value = round(value * 100, 4)
            prices.setdefault((level, position), set()).add(value)
    values = unique(prices)
    return {
        level: RlmPrices(*(values[(level, position)] for position in (1, 2, 3, 4)))
        for level in {level for level, _ in values}
        if all((level, position) in values for position in (1, 2, 3, 4))
    }


def parse_rows(lines: list[str]) -> dict[int, RlmPrices]:
    """Reads tables with one row per voltage level and the four prices in columns."""
    readings = {}
    for i, line in enumerate(lines):
        values = numbers(line)
        if len(values) < 4:
            continue
        reading = next((c for c in _candidates(values) if c.is_consistent()), None)
        if reading is not None and not is_hypothetical(lines, i):
            readings[i] = reading
    sides = label_sides(lines, list(readings))
    found: dict[int, set[RlmPrices]] = {}
    previous = None
    for i, reading in readings.items():
        level = row_level(lines, i, previous, sides[i])
        if level is not None:
            found.setdefault(level, set()).add(reading)
            previous = level
    return unique(found)


def unique(found: dict) -> dict:
    """Returns the single reading of each key. A reading that holds the gross prices
    of another one is skipped. A key with still different readings, e.g. a level of
    the standard table and of a table of another tariff, is dropped, as it is unclear
    which one is meant."""
    found = {
        key: {r for r in readings if not any(is_gross_of(n, r) for n in readings)}
        for key, readings in found.items()
    }
    for key, readings in found.items():
        if len(readings) > 1:
            log.warning("different prices for %s, dropped: %s", key, readings)
    return {key: next(iter(r)) for key, r in found.items() if len(r) == 1}


def is_gross_of(net: RlmPrices, gross: RlmPrices) -> bool:
    """Tells whether gross holds the prices of net plus VAT."""
    if (
        not isinstance(net, RlmPrices)
        or not isinstance(gross, RlmPrices)
        or net == gross
    ):
        return False
    return all(
        is_gross(getattr(net, field.name), getattr(gross, field.name))
        for field in fields(RlmPrices)
    )


def is_daily(annual: float, daily: float) -> bool:
    """Tells whether daily is the annual price per day (rounded to cents)."""
    return abs(daily * 365 - annual) <= 0.01


def parse_bands(lines: list[str]) -> dict[int, RlmPrices]:
    """Reads tables with one row per voltage level and band of utilisation time and
    the power and the energy price in columns, e.g. one table below and one from
    2,500 h. A column with the power price per day next to the annual one is
    skipped."""
    rows: dict[int, tuple[str, list[float]]] = {}
    band = None
    for i, line in enumerate(lines):
        below, from_limit = BAND_LOW.search(line), BAND_HIGH.search(line)
        if below and not from_limit:
            band = "below"
        elif from_limit and not below:
            band = "from"
        elif below and from_limit:
            band = None  # header of a table with both bands
        values = numbers(line)
        if len(values) == 3 and is_daily(values[0], values[1]):
            values = [values[0], values[2]]  # annual, daily power price, energy price
        if band is not None and len(values) == 2:
            rows[i] = (band, values)
    sides = label_sides(lines, list(rows))
    pairs: dict[tuple[int, str], set[tuple[float, float]]] = {}
    previous = None
    for i, (band, values) in rows.items():
        level = row_level(lines, i, previous, sides[i])
        if level is not None:
            if not is_hypothetical(lines, i):
                pairs.setdefault((level, band), set()).add((values[0], values[1]))
            previous = level
    # rows of other tables under a band, e.g. monthly power prices, give no
    # consistent prices with the other band
    found: dict[int, set[RlmPrices]] = {}
    for (level, band), below in pairs.items():
        if band != "below":
            continue
        for low in below:
            for high in pairs.get((level, "from"), ()):
                reading = RlmPrices(*low, *high)
                if reading.is_consistent():
                    found.setdefault(level, set()).add(reading)
    return unique(found)


def parse_transposed(lines: list[str]) -> dict[int, RlmPrices]:
    """Reads tables with a block per voltage level, a row for the energy and one for
    the power price, and the bands in columns (net and gross, or net only)."""
    prices: dict[int, RlmPrices] = {}
    level, start = None, 0
    rows: dict[str, list[float]] = {}
    for i, line in enumerate(lines):
        values = numbers(line)
        if not values:
            # a short heading, not a level named in running text
            if len(line.strip()) <= MAX_LABEL_LENGTH and (
                (found := voltage_level(line)) is not None
            ):
                level, start, rows = found, i, {}
            continue
        if level is None or level in prices or i - start > MAX_BLOCK_LINES:
            continue
        lower = line.lower()
        if "arbeitspreis" in lower:
            rows["energy"] = values
        elif "leistungspreis" in lower:
            rows["power"] = values
        if "energy" in rows and "power" in rows:
            energy, power = rows["energy"], rows["power"]
            for step in (2, 1):  # net and gross columns, or net columns only
                if len(energy) > step and len(power) > step:
                    reading = RlmPrices(power[0], energy[0], power[step], energy[step])
                    if reading.is_consistent():
                        prices[level] = reading
                        break
    return prices


PARSERS: tuple[Callable[[list[str]], dict[int, RlmPrices]], ...] = (
    parse_article_ids,
    parse_rows,
    parse_bands,
    parse_transposed,
)


def parse_rlm_prices(sheet_text: str) -> dict[int, RlmPrices]:
    """Returns the consistent RLM prices of each voltage level found in a price sheet.

    Each parser reads one layout and only consistent readings are used. A level is
    dropped if the parsers disagree on its prices, and levels with the same prices
    are dropped, as at least one of them is labelled wrongly.
    """
    lines = sheet_text.splitlines()
    readings: dict[int, set[RlmPrices]] = {}
    for parser in PARSERS:
        for level, reading in parser(lines).items():
            if reading.is_consistent():
                readings.setdefault(level, set()).add(reading)
    prices = {}
    for level, found in readings.items():
        if len(found) == 1:
            prices[level] = found.pop()
        else:
            log.warning("parsers disagree on voltage level %s: %s", level, found)
    values = list(prices.values())
    for level, reading in list(prices.items()):
        if values.count(reading) > 1:
            log.warning("same prices for several voltage levels: %s", reading)
            del prices[level]
    return dict(sorted(prices.items()))
