# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Text extraction from price sheets."""

import io
import logging

import pdfplumber

# pdfminer logs every font it cannot map, which says nothing about the tables
logging.getLogger("pdfminer").setLevel(logging.ERROR)


def pdf_text(content: bytes) -> str:
    """Returns the text of a PDF with the column layout of its tables.

    Columns stay aligned across lines, which the parsers use to tell a label wrapped
    around a row of prices from text beside the table.
    """
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        return "\n".join(page.extract_text(layout=True) or "" for page in pdf.pages)
