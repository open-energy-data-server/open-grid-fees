# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
import pytest
from open_grid_fees.parsers.time_windows import (
    Module3Windows,
    parse_module_3_windows,
)

from tests.sheets import (
    MODULE_3_WINDOWS_AMBIGUOUS,
    MODULE_3_WINDOWS_COLUMNS,
    MODULE_3_WINDOWS_CUT,
    MODULE_3_WINDOWS_MIDDLE,
    MODULE_3_WINDOWS_ROWS,
    MODULE_3_WINDOWS_SENTENCE,
    MODULE_3_WINDOWS_STATED,
    MODULE_3_WINDOWS_TOP,
)


def hm(text: str) -> int:
    hours, minutes = text.split(":")
    return int(hours) * 60 + int(minutes)


def windows(*spans: str) -> tuple[tuple[int, int], ...]:
    """("17:00-20:00", ...) as windows in minutes of the day."""
    return tuple(
        sorted((hm(a), hm(b) % 1440) for a, b in (span.split("-") for span in spans))
    )


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            MODULE_3_WINDOWS_ROWS,
            Module3Windows((1, 4), windows("16:45-19:45"), windows("00:45-05:30")),
        ),
        (
            MODULE_3_WINDOWS_COLUMNS,
            Module3Windows((1, 4), windows("17:30-19:30"), windows("02:00-04:00")),
        ),
        (
            MODULE_3_WINDOWS_MIDDLE,
            Module3Windows(
                (1, 4),
                windows("00:00-00:30", "11:45-13:45", "16:45-18:30", "22:00-24:00"),
                windows("01:15-07:30"),
            ),
        ),
        (
            MODULE_3_WINDOWS_TOP,
            Module3Windows(
                (1, 2, 3, 4),
                windows("12:45-14:00", "17:30-19:45"),
                windows("00:00-07:30", "21:45-24:00"),
            ),
        ),
        (
            MODULE_3_WINDOWS_STATED,
            Module3Windows(
                (1, 2, 3, 4),
                windows("17:00-20:00", "22:00-23:00"),
                windows("11:00-15:00", "23:00-06:00"),
            ),
        ),
        (
            MODULE_3_WINDOWS_SENTENCE,
            Module3Windows(
                (1, 2, 4),
                windows("10:00-14:00", "18:00-20:00"),
                windows("00:00-07:00", "22:00-24:00"),
            ),
        ),
    ],
)
def test_windows_of_real_sheets(text, expected):
    assert parse_module_3_windows(text, 2026) == expected


def test_lines_that_fit_the_cells_in_two_ways_give_no_windows():
    assert parse_module_3_windows(MODULE_3_WINDOWS_AMBIGUOUS, 2027) is None


def test_a_window_going_on_in_the_next_line_gives_no_windows():
    assert parse_module_3_windows(MODULE_3_WINDOWS_CUT, 2026) is None


def test_windows_differing_between_the_quarters_give_none():
    text = MODULE_3_WINDOWS_COLUMNS.replace("17:30 - 19:30\n", "18:00 - 20:00\n")
    assert parse_module_3_windows(text, 2026) is None


def test_overlapping_windows_give_none():
    text = MODULE_3_WINDOWS_STATED.replace("23:00-06:00", "19:00-06:00")
    assert parse_module_3_windows(text, 2026) is None


def test_a_high_tariff_of_less_than_two_hours_gives_none():
    text = MODULE_3_WINDOWS_ROWS.replace("16:45 – 19:45", "16:45 – 18:00")
    assert parse_module_3_windows(text, 2026) is None


def test_no_windows_before_2025():
    assert parse_module_3_windows(MODULE_3_WINDOWS_ROWS, 2024) is None


def test_windows_cover_the_day_once_with_the_standard_tariff():
    # a line of the ST cell given to the HT would leave a gap
    text = MODULE_3_WINDOWS_ROWS.replace("19:45 – 00:00", "20:00 – 00:00")
    assert parse_module_3_windows(text, 2026) is None
