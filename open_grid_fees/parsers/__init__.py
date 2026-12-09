# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Parsers that read grid fees from the text of a price sheet.

Each module reads one customer group and contains one parser per known table layout.
A parser returns only readings that pass the checks of its customer group, so an
unknown layout leads to missing values, not to wrong ones.
"""
