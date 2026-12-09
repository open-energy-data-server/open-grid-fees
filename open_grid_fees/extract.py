# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Text extraction from price sheets."""

import io
import logging

import pdfplumber

# pdfminer logs every font it cannot map, which says nothing about the tables
logging.getLogger("pdfminer").setLevel(logging.ERROR)

# characters of the Symbol font, which some PDFs keep in the Private Use Area
SYMBOL_FONT = str.maketrans(
    {
        "\uf03c": "<",
        "\uf03d": "=",
        "\uf03e": ">",
        "\uf0a3": "≤",
        "\uf0b3": "≥",
        "\uf0b4": "×",
        "\uf02d": "-",
    }
)


def pdf_text(content: bytes) -> str:
    """Returns the text of a PDF with the column layout of its tables.

    Columns stay aligned across lines, which the parsers use to tell a label wrapped
    around a row of prices from text beside the table. Characters of the Symbol font
    such as "<" and "≥" are mapped to Unicode.
    """
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        text = "\n".join(page.extract_text(layout=True) or "" for page in pdf.pages)
    return text.translate(SYMBOL_FONT)
