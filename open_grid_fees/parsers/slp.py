# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Grid fees for consumers with standard load profiles (SLP), i.e. without load
profile metering, such as households and small businesses.

The price sheets state an annual base price (EUR/a) and an energy price (ct/kWh).
Unlike the RLM prices, these two numbers cannot be checked against each other. A
reading is therefore only used if

- both prices lie within wide bounds around all known prices,
- the gross prices, where the sheet states them, are the net prices plus VAT,
- the row is not one of the special tariffs for storage heaters, heat pumps, etc.,
- and all parsers that find prices in a sheet agree on them.
"""

import logging
import re
from collections.abc import Callable
from dataclasses import dataclass

from open_grid_fees.parsers.common import (
    NUMBER,
    VOLTAGE,
    is_hypothetical,
    label,
    numbers,
    parse_number,
    text_blocks,
)

log = logging.getLogger(__name__)

# bounds far around all known prices: smaller or larger numbers are other units,
# special tariffs or other columns
MIN_BASE_PRICE_EUR_PER_YEAR = 10
MAX_BASE_PRICE_EUR_PER_YEAR = 500
MIN_ENERGY_PRICE_CT_PER_KWH = 1
MAX_ENERGY_PRICE_CT_PER_KWH = 25
# German VAT; the gross prices are rounded to 2 decimals
VAT = 0.19
GROSS_TOLERANCE = 0.011
# the rows of a table follow the header or the row before within this many lines
MAX_ROW_GAP = 6
# headers are short, longer lines are running text
MAX_HEADER_WORDS = 10
# a "Grundpreis" row is followed by its "Arbeitspreis" row within this many lines
MAX_PRICE_ROW_GAP = 4

# standardised article numbers: 1-02-0-001 base price, 1-02-0-002 energy price
ARTICLE_ID = re.compile(r"\b1-02-0-00([12])\b")
DAILY = re.compile(r"(€|EUR)\s*/\s*(Tag|d)\b", re.I)
EUR_PER_KWH = re.compile(r"(€|EUR)\s*/\s*kWh", re.I)
BASE = re.compile(r"grund(-?\s*preis|betrag|-)", re.I)
ENERGY = re.compile(r"arbeits(-?\s*preis|-)", re.I)
# an empty cell, e.g. no base price
EMPTY_CELL = re.compile(r"(?<!\S)[-–—─](?!\S)")
# columns of special tariffs or credits next to the base and the energy price
OTHER_COLUMN = re.compile(r"gutschrift|rabatt|reduktion|leistungspreis", re.I)
# rows of special tariffs, which are no SLP prices
SPECIAL = re.compile(
    r"speicherheiz|wärmespeicher|wärmepumpe|elektromobil|lade|beleuchtung"
    r"|unterbrechbar|steuerbar|modul|schwachlast|niedertarif|hochtarif|\bnt\b|\bht\b"
    r"|gutschrift|rabatt|reduktion|bestand",
    re.I,
)

# a row of a tariff graded by consumption, e.g. "0 2.000" (kWh), is no standard tariff
CONSUMPTION_BAND = re.compile(
    r"(ab\s+)?\d[\d.]*(\s*(-|–|bis)\s*|\s+)\d[\d.]*(\s*kwh)?", re.I
)


@dataclass(frozen=True)
class SlpPrices:
    """Grid fees for consumers with standard load profiles."""

    base_price_eur_per_year: float
    energy_price_ct_per_kwh: float

    def is_plausible(self) -> bool:
        """Checks that both prices lie within the bounds of all known prices."""
        return (
            MIN_BASE_PRICE_EUR_PER_YEAR
            <= self.base_price_eur_per_year
            <= MAX_BASE_PRICE_EUR_PER_YEAR
            and MIN_ENERGY_PRICE_CT_PER_KWH
            <= self.energy_price_ct_per_kwh
            <= MAX_ENERGY_PRICE_CT_PER_KWH
        )


def is_gross(net: float, gross: float) -> bool:
    """Tells whether gross is the net price plus VAT, rounded to 2 decimals."""
    return abs(net * (1 + VAT) - gross) <= GROSS_TOLERANCE


def is_gross_of(net: SlpPrices, gross: SlpPrices) -> bool:
    return is_gross(net.base_price_eur_per_year, gross.base_price_eur_per_year) and (
        is_gross(net.energy_price_ct_per_kwh, gross.energy_price_ct_per_kwh)
    )


def net_prices(values: list[float], columns: int) -> list[float] | None:
    """Returns the net prices of a row with one value per column, or with the net
    and the gross price of each column, either side by side or net prices first.
    With net and gross prices, the last columns may be empty. Returns None if the
    values fit none of these layouts."""
    if len(values) == columns:
        if columns == 2 and is_gross(*values):
            return None  # the net and the gross price of one column
        return values
    if len(values) % 2 or len(values) > 2 * columns:
        return None
    half = len(values) // 2
    pairs = [values[0::2], values[1::2]]  # net, gross, net, gross
    blocks = [values[:half], values[half:]]  # net, net, gross, gross
    for net, gross in (pairs, blocks):
        if all(is_gross(n, g) for n, g in zip(net, gross, strict=True)):
            return net
    return None


def is_special(lines: list[str], index: int) -> bool:
    """Tells whether the row at index names a special tariff. A row without a label
    of its own is labelled by the lines around it."""
    text = label(lines[index])
    if CONSUMPTION_BAND.fullmatch(text):
        return True
    if not text:
        above, below = text_blocks(lines, index)
        text = f"{above} {below}"
    return bool(SPECIAL.search(text))


def parse_article_ids(lines: list[str]) -> SlpPrices | None:
    """Reads sheets that list each price with its article number, e.g.
    "1-02-0-001 ... Grundpreis 33,36 39,70 €/a". The first number after the
    article number is taken, which is the net price if a gross price follows. Prices
    per day and in EUR/kWh are converted."""
    prices: dict[int, set[float]] = {}
    for i, line in enumerate(lines):
        match = ARTICLE_ID.search(line)
        if not match or is_hypothetical(lines, i):
            continue
        rest = VOLTAGE.sub(" ", line[match.end() :])
        found = list(NUMBER.finditer(rest))
        if not found:
            continue
        position = int(match.group(1))
        value = parse_number(found[0].group())
        # the unit of the first number: before it or up to the next number
        after = rest[found[0].end() : found[1].start() if len(found) > 1 else None]
        unit = rest[: found[0].start()] + after
        if position == 1 and DAILY.search(unit):
            value = round(value * 365, 2)
        elif position == 2 and EUR_PER_KWH.search(unit):
            value = round(value * 100, 4)
        prices.setdefault(position, set()).add(value)
    # an article listed with different prices, e.g. in two tables, is ambiguous
    if any(len(prices.get(position, ())) != 1 for position in (1, 2)):
        return None
    return SlpPrices(*(next(iter(prices[position])) for position in (1, 2)))


def parse_columns(lines: list[str]) -> SlpPrices | None:
    """Reads tables with a header naming the base and the energy price, in either
    order, and a row with the prices below it, net only or net and gross. Rows of
    special tariffs are skipped. If the other rows of the table hold different
    prices, e.g. one row per voltage level, the table is ambiguous and not read."""
    for i, line in enumerate(lines):
        base, energy = BASE.search(line), ENERGY.search(line)
        if not base or not energy or len(line.split()) > MAX_HEADER_WORDS:
            continue
        if is_hypothetical(lines, i):
            continue
        columns = sorted(
            [(base.start(), "base"), (energy.start(), "energy")]
            + [(m.start(), "other") for m in OTHER_COLUMN.finditer(line)]
        )
        last = i  # the header or the last row of the table
        readings = set()
        for j in range(i + 1, len(lines)):
            if j - last > MAX_ROW_GAP or (
                BASE.search(lines[j]) and ENERGY.search(lines[j])
            ):
                break  # the end of the table or the next header
            values = numbers(lines[j])
            if not values:
                continue
            if is_special(lines, j):
                last = j
                continue
            end = list(NUMBER.finditer(lines[j]))[-1].end()
            if EMPTY_CELL.search(lines[j][:end]):
                break  # a price before the last one is missing, e.g. the base price
            net = net_prices(values, len(columns))
            found = dict(zip([name for _, name in columns], net or [], strict=False))
            if "base" not in found or "energy" not in found:
                if readings:
                    break  # the rows of prices have ended
                continue
            reading = SlpPrices(found["base"], found["energy"])
            if not reading.is_plausible():
                break
            last = j
            if any(is_gross_of(net, reading) for net in readings):
                continue  # a row of gross prices below the net ones
            readings.add(reading)
        if readings:
            return readings.pop() if len(readings) == 1 else None
    return None


def _price_row(lines: list[str], index: int, name: re.Pattern) -> float | None:
    """Returns the net price of a row labelled with name at index, with the prices
    on the same line or on one of the two lines below. Checks the gross price if the
    row states one."""
    text = label(lines[index]).lower()
    if not name.match(text) or SPECIAL.search(text):
        return None
    for j in range(index, min(index + 3, len(lines))):
        values = numbers(lines[j])
        if j > index and label(lines[j]):
            return None  # another row
        if values:
            if len(values) >= 2 and not is_gross(values[0], values[1]):
                return None
            return values[0]
    return None


ROW_BASE = re.compile(r"(netto-?|jahres|jährlicher\s)?grundpreis\b")
ROW_ENERGY = re.compile(r"(netto-?|wirk)?arbeitspreis\b")


def parse_rows(lines: list[str]) -> SlpPrices | None:
    """Reads tables with a row for the base price and a row for the energy price, in
    either order, net only or net and gross. Rows of special tariffs are skipped, and
    a special tariff between the two rows ends the table."""
    for i in range(len(lines)):
        if is_hypothetical(lines, i):
            continue
        for first, second in ((ROW_BASE, ROW_ENERGY), (ROW_ENERGY, ROW_BASE)):
            price = _price_row(lines, i, first)
            if price is None:
                continue
            for j in range(i + 1, min(i + 1 + MAX_PRICE_ROW_GAP, len(lines))):
                if SPECIAL.search(lines[j]):
                    break
                other = _price_row(lines, j, second)
                if other is not None:
                    base, energy = (
                        (price, other) if first is ROW_BASE else (other, price)
                    )
                    reading = SlpPrices(base, energy)
                    if reading.is_plausible():
                        return reading
                    break
    return None


PARSERS: tuple[Callable[[list[str]], SlpPrices | None], ...] = (
    parse_article_ids,
    parse_columns,
    parse_rows,
)


def parse_slp_prices(sheet_text: str) -> SlpPrices | None:
    """Returns the SLP prices of a price sheet, or None if none are found or the
    parsers disagree on them."""
    lines = sheet_text.splitlines()
    readings = set()
    for parser in PARSERS:
        reading = parser(lines)
        if reading is not None and reading.is_plausible():
            readings.add(reading)
    if len(readings) > 1:
        log.warning("parsers disagree on the SLP prices: %s", readings)
        return None
    return readings.pop() if readings else None
