# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later

from open_grid_fees.extract import SYMBOL_FONT


def test_symbol_font_characters_are_mapped():
    # Energienetze Mittelrhein: "Benutzungsdauer < 2.500 h" in the Symbol font
    assert "Benutzungsdauer  2.500 h".translate(SYMBOL_FONT) == (
        "Benutzungsdauer < 2.500 h"
    )
    assert " 2.500 h".translate(SYMBOL_FONT) == "≥ 2.500 h"
