# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Reading the time windows of Modul 3 of § 14a EnWG.

The DSO sets the windows of the high tariff (HT) and the low tariff (NT) for a year;
the standard tariff (ST) applies at all other times. The windows apply in the
quarters the DSO names, at least two, and are the same in each of them (BDEW
Anwendungshilfe Modul 3).

There is no check like the one of Anlage 4 StromNEV: the DSOs derive the windows
from different load profiles. So only clear layouts are read, with windows of whole
quarter hours:

- a line naming one tariff and its windows, e.g. "Hochtarif 10,41 17:30 - 19:30";
- a column per quarter, with a window or a dash, below a header naming the quarters;
- cells of several lines, where the windows of a tariff stand above and below its
  label. All ways to give the lines to the labels are tried; if they give different
  windows, the sheet gives none.

The quarters come from the columns, or from a statement such as "Q1 + Q4", "Q1 bis
Q4", "1. und 4. Quartal" or a row of "ja" and "nein" for the four quarters.

A reading must have windows of both tariffs that do not overlap, at least 2 hours of
the HT and 15 minutes of the NT a day (BNetzA), and one set of quarters, at least
two. With the windows of the ST, the three tariffs must cover each quarter hour of the
day once. A window cut at the end of a line, e.g. "von 23 Uhr bis", gives no reading.
"""

import itertools
import re
from dataclasses import dataclass

from open_grid_fees.parsers.common import is_hypothetical
from open_grid_fees.parsers.time_variable import FIRST_YEAR, LABELS, in_context

MIN_HIGH_MINUTES = 120
MIN_LOW_MINUTES = 15
MIN_QUARTERS = 2
# a header names the quarters at most this many lines above the windows
HEADER_LINES = 8
# a line of windows without a label belongs to a label at most this many lines away
NEAR_LINES = 2
MAX_LOOSE_LINES = 8
DAY = 24 * 60

# a time of day with minutes or "Uhr", e.g. 17:30, 0:00 or 17 Uhr
_TIME = r"(\d{1,2})(?::(\d{2}))?\s*(Uhr)?"
RANGE = re.compile(
    r"(?<![\d.,:/-])" + _TIME + r"\s*(?:-|–|bis)\s*" + _TIME + r"(?![\d.,:])", re.I
)
DASH = re.compile(r"(?<!\S)[-–](?!\S)")
# a window cut at the end of the line, e.g. "sowie von 23 Uhr bis"
CUT = re.compile(
    r"(\b(von|bis|und|sowie)\s*(\d{1,2}(:\d{2})?\s*(Uhr)?)?"
    r"|\d{1,2}(:\d{2})?\s*(Uhr)?\s*(bis|[-–]))\s*$",
    re.I,
)
STANDARD = re.compile(r"standard|\bST\b", re.I)
TARIFFS = {"high": LABELS["high"], "standard": STANDARD, "low": LABELS["low"]}
# general rules of the BNetzA, not the quarters of the DSO
RULES = re.compile(r"mindestens|einzelne|beschränkt|beschraenkt", re.I)

ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4}
ORDINALS = {"ersten": 1, "zweiten": 2, "dritten": 3, "vierten": 4}
QUARTER_NAME = re.compile(
    r"quartal\s*([1-4]|IV|I{1,3})\b|\b([1-4])\.\s*quartal|\bQ\s?([1-4])\b", re.I
)
QUARTER_LIST = re.compile(r"\bQ\s?[1-4](?:\s*(?:[+,&/]|und)\s*Q\s?[1-4])+\b", re.I)
QUARTER_SPAN = re.compile(
    r"\bQ\s?([1-4])\s*(?:bis|-|–)\s*Q\s?([1-4])\b|quartale?\s*([1-4])\s*(?:bis|-|–)\s*([1-4])\b",
    re.I,
)
QUARTER_NUMBERS = re.compile(
    r"\b([1-4])\.(?:\s*(?:,|und|\+)\s*[1-4]\.)+\s*quartal", re.I
)
QUARTER_WORDS = re.compile(
    r"\b(ersten|zweiten|dritten|vierten)\b(?:[^.]{0,40}?\b(ersten|zweiten|dritten|vierten)\b)*[^.]{0,40}?quartal",
    re.I,
)
YES_NO = re.compile(r"\b(ja|nein)\b", re.I)


@dataclass(frozen=True)
class Module3Windows:
    """The daily windows of the high and the low tariff, as (start, end) in minutes
    of the day, and the quarters in which they apply."""

    quarters: tuple[int, ...]
    high: tuple[tuple[int, int], ...]
    low: tuple[tuple[int, int], ...]

    def is_plausible(self) -> bool:
        if len(self.quarters) < MIN_QUARTERS or not self.high or not self.low:
            return False
        if minutes(self.high) < MIN_HIGH_MINUTES or minutes(self.low) < MIN_LOW_MINUTES:
            return False
        return not overlap(self.high, self.low) and (
            minutes(self.high) + minutes(self.low) < DAY
        )


def minutes(windows: tuple[tuple[int, int], ...]) -> int:
    """Returns the minutes a day covered by the windows."""
    return sum((end - start) % DAY or DAY for start, end in windows)


def covered(windows: tuple[tuple[int, int], ...]) -> set[int]:
    """Returns the quarter hours of the day covered by the windows."""
    return {
        (start + step) % DAY // 15
        for start, end in windows
        for step in range(0, (end - start) % DAY or DAY, 15)
    }


def overlap(a, b) -> bool:
    return bool(covered(a) & covered(b))


def parse_time(hours: str, mins: str) -> int | None:
    """Returns a time of day in minutes, or None if it is no whole quarter hour."""
    value = int(hours) * 60 + int(mins or 0)
    if int(hours) > 24 or int(mins or 0) >= 60 or value > DAY or value % 15:
        return None
    return value


def windows_of(text: str) -> list[tuple[int, int] | None] | None:
    """Returns the windows and dashes of a text in their order, or None if a time is
    no quarter hour."""
    tokens = []
    ranges = list(RANGE.finditer(text))
    # dashes outside the windows, e.g. "17:30 - 19:30   -   -"
    blanked = RANGE.sub(lambda m: " " * len(m[0]), text)
    for match in sorted([*ranges, *DASH.finditer(blanked)], key=lambda m: m.start()):
        if match.re is DASH:
            tokens.append(None)
            continue
        h1, m1, uhr1, h2, m2, uhr2 = match.groups()
        if not (m1 and m2) and not (uhr1 or uhr2):
            continue  # e.g. a range of numbers, not of times
        start, end = parse_time(h1, m1), parse_time(h2, m2)
        if start is None or end is None or start % DAY == end % DAY:
            return None
        tokens.append((start % DAY, end % DAY))
    return tokens


def header_quarters(lines: list[str], index: int) -> list[int]:
    """Returns the quarters a header above a line names, in their order."""
    for k in range(index - 1, max(-1, index - HEADER_LINES - 1), -1):
        names = [
            int(number) if number.isdigit() else ROMAN[number.upper()]
            for groups in QUARTER_NAME.findall(lines[k])
            for number in groups
            if number
        ]
        if len(names) >= MIN_QUARTERS:
            return names
    return []


def stated_quarters(lines: list[str], context: list[bool]) -> set[tuple[int, ...]]:
    """Returns the sets of quarters the text of Modul 3 states."""
    found = set()
    for i, line in enumerate(lines):
        if not context[i] or RULES.search(line):
            continue
        two_lines = line + " " + (lines[i + 1] if i + 1 < len(lines) else "")
        for match in QUARTER_LIST.finditer(line):
            found.add(tuple(sorted({int(q) for q in re.findall(r"[1-4]", match[0])})))
        for match in QUARTER_SPAN.finditer(line):
            first, last = (int(q) for q in match.groups() if q)
            found.add(tuple(range(first, last + 1)))
        for match in QUARTER_NUMBERS.finditer(line):
            found.add(tuple(sorted({int(q) for q in re.findall(r"[1-4]", match[0])})))
        for match in QUARTER_WORDS.finditer(two_lines):
            words = re.findall(r"ersten|zweiten|dritten|vierten", match[0], re.I)
            found.add(tuple(sorted({ORDINALS[w.lower()] for w in words})))
        answers = YES_NO.findall(line)
        if len(answers) == 4 and not RANGE.search(line):
            found.add(tuple(q + 1 for q, a in enumerate(answers) if a.lower() == "ja"))
    return found


def line_windows(lines: list[str], index: int, text: str):
    """Returns the windows of a line and the quarters they apply in, if the line
    has a column per quarter; None for a line without windows. Raises ValueError for
    windows that are unclear."""
    tokens = windows_of(text)
    if tokens is None:
        raise ValueError("a time is no quarter hour")
    if not any(tokens):
        return None
    last = list(RANGE.finditer(text))[-1]
    if CUT.search(text[last.end() :]):
        raise ValueError("the windows go on in the next line")
    header = header_quarters(lines, index)
    if len(tokens) == len(header) and (None in tokens or len(set(tokens)) == 1):
        # one window or a dash per quarter
        windows = {token for token in tokens if token}
        if len(windows) != 1:
            raise ValueError("the windows differ between the quarters")
        applied = tuple(q for q, token in zip(header, tokens, strict=True) if token)
        return (windows.pop(),), applied
    if None in tokens:
        raise ValueError("dashes without a header of quarters")
    return tuple(sorted(set(tokens))), None


def partitions_the_day(windows: dict[str, tuple]) -> bool:
    """Tells whether the windows of the three tariffs cover each quarter hour of the
    day once."""
    hours = [covered(w) for w in windows.values()]
    return sum(len(h) for h in hours) == DAY // 15 and len(set().union(*hours)) == (
        DAY // 15
    )


def touch(windows: tuple[tuple[int, int], ...]) -> bool:
    """Tells whether two windows of a tariff touch, e.g. 17:00-22:00 and 22:00-24:00,
    which a sheet would give as one window; windows meeting at midnight may stand
    apart, e.g. 22:00-24:00 and 0:00-6:00."""
    ends = {end for _, end in windows if end}
    return any(start in ends for start, _ in windows if start)


def assignments(rows: list[tuple], anchors: list[tuple[int, str]]):
    """Yields the ways to give the lines of windows without a label to the cells of
    the labels close by.

    A cell of several lines holds one label; the cells of a table follow each other,
    so a line goes to a label above or below it, and the lines between two labels
    are split once. The labels of a table stand at the top, in the middle or at the
    bottom of their cells.
    """
    loose = [row for row in rows if not row[1]]
    windowed = {row[0] for row in rows if row[1]}
    items = sorted(
        [(i, "anchor", tariff) for i, tariff in anchors]
        + [(row[0], "loose", row) for row in loose]
    )
    clusters, current = [], []
    for item in items:
        if current and item[0] - current[-1][0] > NEAR_LINES:
            clusters.append(current)
            current = []
        current.append(item)
    clusters.append(current)
    options = []
    for cluster in clusters:
        labels = [(i, tariff) for i, kind, tariff in cluster if kind == "anchor"]
        lines = [(i, row) for i, kind, row in cluster if kind == "loose"]
        if not lines or not labels:
            continue  # no loose lines, or none close to a label
        if len({tariff for _, tariff in labels}) != len(labels) or len(lines) > (
            MAX_LOOSE_LINES
        ):
            return
        options.append(list(cluster_cells(labels, lines, windowed)))
    for choice in itertools.product(*options):
        yield [cell for cells in choice for cell in cells]


def cluster_cells(labels, lines, windowed):
    """Yields the cells of one table: the lines split between its labels.

    The labels of a table all stand in the first line of their cells, all in the
    last line, or all in the middle, at most half a line off the mean of the lines
    of windows of the cell; a label line with windows is a line of its cell.
    """
    gaps = [
        [(i, row) for i, row in lines if labels[k][0] < i < labels[k + 1][0]]
        for k in range(len(labels) - 1)
    ]
    above = [(i, row) for i, row in lines if i < labels[0][0]]
    below = [(i, row) for i, row in lines if i > labels[-1][0]]
    for splits in itertools.product(*(range(len(gap) + 1) for gap in gaps)):
        members = [list(above)] + [[] for _ in labels[1:]]
        for k, (gap, split) in enumerate(zip(gaps, splits, strict=True)):
            members[k] += gap[:split]
            members[k + 1] += gap[split:]
        members[-1] += below
        positions = [
            [i for i, _ in cell] + ([label] if label in windowed else [])
            for (label, _), cell in zip(labels, members, strict=True)
        ]
        aligned = {
            "top": all(
                label <= min(at)
                for (label, _), at in zip(labels, positions, strict=True)
                if at
            ),
            "bottom": all(
                label >= max(at)
                for (label, _), at in zip(labels, positions, strict=True)
                if at
            ),
            "middle": all(
                abs(label - sum(at) / len(at)) <= 0.5
                for (label, _), at in zip(labels, positions, strict=True)
                if at
            ),
        }
        if any(aligned.values()):
            yield [
                (tariff, row)
                for (_, tariff), cell in zip(labels, members, strict=True)
                for _, row in cell
            ]


def parse_module_3_windows(sheet_text: str, year: int) -> Module3Windows | None:
    """Returns the windows of Modul 3 of a price sheet, or None if they are not
    clear."""
    if year < FIRST_YEAR:
        return None
    lines = sheet_text.splitlines()
    context = in_context(lines)
    # (line, tariff or None, windows, quarters of its columns or None)
    rows, anchors = [], []
    for i, line in enumerate(lines):
        if not context[i] or is_hypothetical(lines, i):
            continue
        tariffs = [tariff for tariff, label in TARIFFS.items() if label.search(line)]
        if len(tariffs) > 1:
            continue  # e.g. a header naming the tariffs
        text = line
        if tariffs:
            label = TARIFFS[tariffs[0]].search(line)
            text = line[: label.start()] + " " * len(label[0]) + line[label.end() :]
            anchors.append((i, tariffs[0]))
        try:
            found = line_windows(lines, i, text)
        except ValueError:
            return None
        if found:
            rows.append((i, tariffs[0] if tariffs else None, *found))
    labelled = [row for row in rows if row[1]]
    for tariff in ("high", "low"):
        if len({row[2] for row in labelled if row[1] == tariff}) > 1:
            return None  # lines of a tariff with different windows
    readings = set()
    for cells in assignments(rows, anchors):
        windows = {tariff: set() for tariff in TARIFFS}
        for row in labelled:
            windows[row[1]].update(row[2])
        for tariff, row in cells:
            windows[tariff].update(row[2])
        windows = {tariff: tuple(sorted(w)) for tariff, w in windows.items()}
        if not windows["high"] or not windows["low"]:
            continue
        if any(touch(w) for w in windows.values()):
            continue
        if windows["standard"]:
            if not partitions_the_day(windows):
                continue
        elif cells:
            continue  # without the standard tariff, the loose lines are unclear
        readings.add((windows["high"], windows["low"]))
    if len(readings) != 1:
        return None  # none, or the lines of windows fit the cells in several ways
    high, low = readings.pop()
    quarters = {row[3] for row in rows if row[3]}
    if not quarters:
        quarters = stated_quarters(lines, context)
    if len(quarters) != 1:
        return None
    reading = Module3Windows(tuple(sorted(quarters.pop())), high, low)
    return reading if reading.is_plausible() else None
