# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The list of price sheets, sources/price_sheets.yml, which is maintained by hand."""

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

MASTR_NUMBER = re.compile(r"SNB\d{12}")
# grid fees are regulated by the StromNEV of July 2005
FIRST_YEAR = 2005
REQUIRED_KEYS = {"mastr_number", "name", "price_sheets"}
# manual: the DSO blocks automated downloads; its sheets are imported by hand with
# `open-grid-fees import` and never downloaded
OPTIONAL_KEYS = {"note", "manual"}


@dataclass(frozen=True)
class PriceSheet:
    """A price sheet of one DSO for one year. Some DSOs publish a file per voltage
    level, so a year may have several."""

    operator_mastr_number: str
    operator_name: str
    year: int
    url: str
    # imported by hand, not downloaded
    manual: bool = False
    # only electricity so far; the column keeps the data format stable for gas
    carrier: str = "electricity"


class SourceError(ValueError):
    """The list of price sheets is invalid."""


def load_price_sheets(path: Path) -> list[PriceSheet]:
    """Reads and validates the list of price sheets.

    Raises:
        SourceError: naming every invalid entry.
    """
    operators = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    if not isinstance(operators, list):
        raise SourceError("the file must hold a list of DSOs")
    errors = []
    sheets = []
    seen = set()
    last_year = date.today().year + 1  # fees are published for the next year
    for index, operator in enumerate(operators):
        if not isinstance(operator, dict):
            errors.append(f"entry {index + 1}: no DSO with keys, but {operator!r}")
            continue
        where = f"entry {index + 1} ({operator.get('name', '?')})"
        missing = REQUIRED_KEYS - operator.keys()
        unknown = operator.keys() - REQUIRED_KEYS - OPTIONAL_KEYS
        if missing or unknown:
            errors.append(
                f"{where}: missing {sorted(missing)}, unknown {sorted(unknown)}"
            )
            continue
        manual = operator.get("manual", False)
        if not isinstance(manual, bool):
            errors.append(f"{where}: manual must be true or false, not {manual!r}")
        number = operator["mastr_number"]
        if not MASTR_NUMBER.fullmatch(str(number)):
            errors.append(f"{where}: {number} is no MaStR number of a DSO (SNB...)")
        if number in seen:
            errors.append(f"{where}: {number} is listed twice")
        seen.add(number)
        price_sheets = operator["price_sheets"] or {}
        if not isinstance(price_sheets, dict):
            errors.append(f"{where}: price_sheets must map years to URLs")
            continue
        for year, urls in price_sheets.items():
            if not isinstance(year, int) or not FIRST_YEAR <= year <= last_year:
                errors.append(
                    f"{where}: {year} is no year from {FIRST_YEAR} to {last_year}"
                )
                continue
            # one URL or a list of URLs, e.g. a file per voltage level
            files = urls if isinstance(urls, list) else [urls]
            if not files or len(set(map(str, files))) < len(files):
                errors.append(f"{where}: {year}: the URLs are empty or repeated")
            for url in files:
                if not str(url).startswith("https://"):
                    errors.append(f"{where}: {year}: {url} is no https URL")
                else:
                    sheets.append(
                        PriceSheet(number, operator["name"], year, url, manual is True)
                    )
    if errors:
        raise SourceError("\n".join(errors))
    return sheets
