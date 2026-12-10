# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Helpers to read numbers and voltage levels from the lines of a price sheet."""

import re

VOLTAGE_LEVELS = {
    1: "HöS",
    2: "HöS/HS",
    3: "HS",
    4: "HS/MS",
    5: "MS",
    6: "MS/NS",
    7: "NS",
}

# a decimal number in German notation, e.g. 1.234,56 or 0,05167123
NUMBER = re.compile(r"(?<![\d.,])\d{1,3}(?:\.\d{3})*,\d+(?![\d,])")
# voltages and transformer ratios such as 0,4 kV or 110/20 kV, which are no prices
VOLTAGE = re.compile(r"\d+(?:,\d+)?\s*(?:/\s*\d+(?:,\d+)?\s*)?kV", re.IGNORECASE)
# labels wrapped around a row of numbers are short, longer lines are running text
MAX_LABEL_LENGTH = 60
# rows of numbers at most this many lines apart belong to the same table
MAX_ROW_GAP = 4
# a label may reach this many characters into the column of the first number, as the
# layout of the text is approximate; text reaching further is running text
MAX_LABEL_OVERHANG = 8


def parse_number(value: str) -> float:
    """Converts a German decimal number like 1.234,56 to float."""
    return float(value.replace(".", "").replace(",", "."))


# the last digit of a price split off by the text extraction: "14,1 4 €/kW/a"
SPLIT_DIGIT = re.compile(r"(\d,\d+) (\d)(?=\s+/?€)")


def join_split_digits(line: str) -> str:
    return SPLIT_DIGIT.sub(r"\1\2", line)


def numbers(line: str) -> list[float]:
    """Returns the decimal numbers of a line, ignoring voltages like 0,4 kV."""
    line = join_split_digits(VOLTAGE.sub(" ", line))
    return [parse_number(n) for n in NUMBER.findall(line)]


def label(line: str) -> str:
    """Returns the text of a line without numbers and voltages."""
    line = join_split_digits(VOLTAGE.sub(" ", line))
    return " ".join(NUMBER.sub(" ", line).split())


def voltage_level(text: str) -> int | None:
    """Returns the voltage level (1 = HöS ... 7 = NS) named in a row label, if any.

    A transformation level without the levels it connects ("Umspannung") is ambiguous
    and returns None.
    """
    t = re.sub(r"(\w)- (\w)", r"\1\2", text.lower())  # "Mittelspan- nung"
    hoechst = re.search(r"h(ö|oe)chst(sp|-)|\bh(ö|oe)s\b", t)
    hoch = re.search(r"hochsp|hoch-|\bhsp?\b", t)
    mittel = re.search(r"mittelsp|mittel-|\bms\b|\bmsp\b|\(m\)", t)
    nieder = re.search(r"niedersp|\bns\b|\bnsp\b|\(n\)|\(mn\)", t)
    # "HS/MS", "Hoch-/Mittelspannung": the transformation between two levels
    pair = re.search(
        r"(\bh(ö|oe)s|\bhsp?|\bmsp?|hoch-?|mittel-?)\s*/\s*"
        r"(hsp?\b|msp?\b|nsp?\b|mittel|nieder)",
        t,
    )
    transformation = "umspann" in t or pair or re.search(r"\busp\b|\(mn\)", t)

    if transformation and "einschl" in t:
        # "Mittelspannung einschl. Umspannung" is the transformation below the level
        for level, found in ((1, hoechst), (3, hoch), (5, mittel)):
            if found:
                return level + 1
        return None
    if transformation:
        if hoechst:
            return 2
        if hoch:
            return 4
        if nieder:
            return 6
        if mittel:  # "Umspannung zur Mittelspannung", "Umspannung in MS"
            return 4
        return None
    named = [
        level
        for level, found in ((1, hoechst), (3, hoch), (5, mittel), (7, nieder))
        if found
    ]
    # a label naming two levels without a transformation, e.g. the labels of two
    # rows read together, is ambiguous
    return named[0] if len(named) == 1 else None


# a row whose prices are dashes, e.g. a level without fees: "Hochspannungsnetz - - - -"
NO_PRICES = re.compile(r"[^\W\d_].*?(\s+[-–]){2,}\s*$")


def text_blocks(lines: list[str], index: int) -> tuple[str, str]:
    """Returns the text lines directly above and below a row of numbers, at most two
    each, which hold the label if it is wrapped around the numbers.

    The lines are cut where the numbers of the row begin, so that text beside the
    table (e.g. a letterhead) is not taken for the label. A single empty line is
    skipped.
    """
    blanked = VOLTAGE.sub(lambda match: " " * len(match[0]), lines[index])
    first_number = NUMBER.search(blanked)
    column = first_number.start() if first_number else None

    def block(indices: range) -> list[str]:
        found: list[str] = []
        empty = 0
        for i in indices:
            if (
                not 0 <= i < len(lines)
                or numbers(lines[i])
                or NO_PRICES.search(lines[i])
            ):
                break  # a row of its own, with prices or dashes
            across = lines[i][column - 1 : column + 1] if column else ""
            overhang = len(lines[i].rstrip()) - (column or 0)
            if len(across) == 2 and across.isalpha() and overhang > MAX_LABEL_OVERHANG:
                break  # running text across the columns of the numbers, no label
            line, end = lines[i], column
            if end:  # keep a word that reaches into the column whole, e.g. "einschl."
                while end < len(line) and not line[end - 1].isspace():
                    if line[end].isspace():
                        break
                    end += 1
            stripped = line[:end].strip()
            if not stripped:
                empty += 1
                if empty > 1:
                    break
                continue
            if len(stripped) > MAX_LABEL_LENGTH:
                break
            found.append(label(stripped))
            if len(found) == 2 or (
                voltage_level(found[-1]) is not None and not continued(i, indices.step)
            ):
                break  # a line naming a level ends the label, unless it is wrapped
        return found

    def continued(i: int, step: int) -> bool:
        """Tells whether the label goes on beyond line i, e.g. "Hoch-/" above
        "Mittelspannung"."""
        upper = i - 1 if step < 0 else i
        if not 0 <= upper < len(lines):
            return False
        return lines[upper][:column].rstrip().endswith(("/", "-"))

    above = block(range(index - 1, index - 4, -1))
    below = block(range(index + 1, index + 4))
    return " ".join(reversed(above)), " ".join(below)


def label_sides(lines: list[str], rows: list[int]) -> dict[int, str | None]:
    """Returns for each row of numbers whether the labels of its table stand above
    or below the rows, or None if this is unclear.

    Rows less than MAX_ROW_GAP lines apart form a table. If a row has a label line
    above and one below, either may be its own. A row with a label on one side only,
    e.g. the first or last of the table, shows which side the labels are on.
    """
    sides: dict[int, str | None] = {}
    tables: list[list[int]] = []
    for row in rows:
        if tables and row - tables[-1][-1] <= MAX_ROW_GAP:
            tables[-1].append(row)
        else:
            tables.append([row])
    for table in tables:
        found = set()
        for row in table:
            if voltage_level(label(lines[row])) is not None:
                continue
            above, below = (
                voltage_level(t) is not None for t in text_blocks(lines, row)
            )
            if above != below:
                found.add("above" if above else "below")
        side = found.pop() if len(found) == 1 else None
        sides.update(dict.fromkeys(table, side))
    return sides


# a label cut after part of a voltage level, e.g. "Mittelspannung/" or "Mittel-"
CUT_LEVEL = re.compile(r"(hoch|mittel|nieder|h(ö|oe)chst|spannung|span)\s*[-/]$", re.I)


def row_level(
    lines: list[str], index: int, previous: int | None, side: str | None = None
) -> int | None:
    """Returns the voltage level of the row of numbers at index.

    The label is taken from the row itself or, if it is wrapped, from the lines
    around it. previous is the level of the row before, which resolves a bare
    "Umspannung" to the transformation below it. side tells whether the labels of
    the table stand "above" or "below" their rows (see label_sides); without it, a
    row between two labels of different levels has no level.
    """
    # without the sign of a negative number in a later column, e.g. "-109,61"
    own = re.sub(r"(\s+-)+$", "", label(lines[index]))
    named = re.search(r"[^\W\d_]", own) is not None  # not e.g. the "-" of "-131,28"
    head = lines[index - 1].strip() if index > 0 else ""
    if named and not numbers(head) and (head.endswith("/") or own.startswith("/")):
        # "Umspannung Mittel-/" above "Niederspannung 12,77 ..." or "Umspannung
        # Höchst-" above "/Hochspannung 17,18 ..."
        if (level := voltage_level(f"{head}{own}")) is not None:
            return level
    above, below = text_blocks(lines, index)
    if CUT_LEVEL.search(own):
        # "Mittelspannung/ 13,67 ..." or "Umspannung Mittel- 16,46 ..." go on below
        if (level := voltage_level(f"{own}{below}")) is not None:
            return level
        if (level := voltage_level(f"{above} {own} {below}")) is not None:
            return level
    if (level := voltage_level(own)) is not None:
        return level
    if "umspann" in own.lower():
        # "Umspannung 8,13 ..." followed by "Mittel-/ Niederspannung"
        if (level := voltage_level(f"{own} {below}")) is not None:
            return level
    wrapped = (
        below.lower().startswith(("einschl", "(", "in "))
        or above.rstrip().endswith("/")
        or above.lower().rstrip().endswith(("einschl.", "inkl."))
        or voltage_level(above) is None
    )
    if wrapped and (level := voltage_level(f"{above} {below}")) is not None:
        return level
    level_above, level_below = voltage_level(above), voltage_level(below)
    if None not in (level_above, level_below) and level_above != level_below:
        return {"above": level_above, "below": level_below}.get(side)
    for level in (level_above, level_below):
        if level is not None:
            return level
    if "umspann" in f"{own} {above} {below}".lower() and previous in (1, 3, 5):
        return previous + 1
    return None


# text introducing the hypothetical fees without the subsidy for the transmission
# grid costs, which DSOs had to publish for 2026 beside their real fees
HYPOTHETICAL = re.compile(
    r"fiktiv|gegeben hätte|ohne (den |einen )?(ünb-|bundes)?zuschuss"
    r"|§\s*118 abs(atz|\.)?\s*5a",
    re.I,
)
# a table of hypothetical fees starts within this many lines of that text
HYPOTHETICAL_LINES = 25


def is_hypothetical(lines: list[str], index: int) -> bool:
    """Tells whether the row at index belongs to a table of hypothetical fees."""
    start = max(0, index - HYPOTHETICAL_LINES)
    return any(HYPOTHETICAL.search(line) for line in lines[start : index + 1])


# German VAT; the gross prices are rounded to 2 decimals
VAT = 0.19
GROSS_TOLERANCE = 0.011


def is_gross(net: float, gross: float) -> bool:
    """Tells whether gross is the net price plus VAT, rounded to 2 decimals."""
    return abs(net * (1 + VAT) - gross) <= GROSS_TOLERANCE
