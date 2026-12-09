# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Building the dataset from the downloaded price sheets.

The build is offline and deterministic: the same cached files give the same CSV files.
"""

import logging
from pathlib import Path

from open_grid_fees.extract import pdf_text
from open_grid_fees.fetch import SHEET_COLUMNS, cache_path
from open_grid_fees.parsers.common import VOLTAGE_LEVELS
from open_grid_fees.parsers.rlm import parse_rlm_prices
from open_grid_fees.parsers.slp import parse_slp_prices

log = logging.getLogger(__name__)

FEE_COLUMNS = [
    "operator_mastr_number",
    "operator_name",
    "year",
    "customer_group",
    "voltage_level",
    "voltage_level_name",
    "component",
    "utilisation",
    "unit",
    "value",
    "source_sha256",
]
COVERAGE_COLUMNS = [
    "year",
    "customer_group",
    "operators",
    "zip_codes",
    "zip_code_share",
]
CUSTOMER_GROUPS = ("rlm", "slp")

# (component, utilisation, unit, field of RlmPrices)
RLM_FEES = (
    ("power_price", "below_2500h", "EUR/kW/a", "power_price_below_eur_per_kw"),
    ("energy_price", "below_2500h", "ct/kWh", "energy_price_below_ct_per_kwh"),
    ("power_price", "from_2500h", "EUR/kW/a", "power_price_from_eur_per_kw"),
    ("energy_price", "from_2500h", "ct/kWh", "energy_price_from_ct_per_kwh"),
)
# (component, unit, field of SlpPrices)
SLP_FEES = (
    ("base_price", "EUR/a", "base_price_eur_per_year"),
    ("energy_price", "ct/kWh", "energy_price_ct_per_kwh"),
)


def build_fees(
    sheets: list[dict[str, str]], cache_dir: Path
) -> tuple[list[dict], list[dict[str, str]]]:
    """Reads the fees of all downloaded price sheets.

    Args:
        sheets: rows of data/price_sheets.csv
        cache_dir: directory of the downloaded files

    Returns:
        The rows of data/grid_fees.csv (one per price) and the rows of
        data/price_sheets.csv with the number of RLM voltage levels read and whether
        the SLP prices were read. Both stay empty for sheets that were never
        downloaded. read_error tells why nothing was read from a sheet, if the reason
        is known.
    """
    fees = []
    updated = []
    for row in sheets:
        # columns of older versions of the file are dropped, new ones added
        sheet = {column: row.get(column, "") for column in SHEET_COLUMNS}
        path = cache_path(cache_dir, sheet["sha256"]) if sheet["sha256"] else None
        if path is None or not path.exists():
            sheet["rlm_levels"] = sheet["slp"] = sheet["read_error"] = ""
            updated.append(sheet)
            continue
        prices, slp = {}, None
        try:
            text = pdf_text(path.read_bytes())
            sheet["read_error"] = check_text(text, sheet["year"])
            if not sheet["read_error"]:
                prices = parse_rlm_prices(text)
                slp = parse_slp_prices(text)
        except Exception as error:
            log.exception("cannot read %s", sheet["url"])
            sheet["read_error"] = f"cannot read the file: {error}"
        if sheet["read_error"]:
            log.warning(
                "%s %s: %s",
                sheet["operator_name"],
                sheet["year"],
                sheet["read_error"],
            )
        sheet["rlm_levels"] = str(len(prices))
        sheet["slp"] = "0" if slp is None else "1"
        updated.append(sheet)
        source = {
            "operator_mastr_number": sheet["operator_mastr_number"],
            "operator_name": sheet["operator_name"],
            "year": sheet["year"],
        }
        for level, reading in prices.items():
            for component, utilisation, unit, field in RLM_FEES:
                fees.append(
                    {
                        **source,
                        "customer_group": "rlm",
                        "voltage_level": level,
                        "voltage_level_name": VOLTAGE_LEVELS[level],
                        "component": component,
                        "utilisation": utilisation,
                        "unit": unit,
                        "value": getattr(reading, field),
                        "source_sha256": sheet["sha256"],
                    }
                )
        for component, unit, field in SLP_FEES if slp is not None else ():
            fees.append(
                {
                    **source,
                    "customer_group": "slp",
                    "voltage_level": "",
                    "voltage_level_name": "",
                    "component": component,
                    "utilisation": "",
                    "unit": unit,
                    "value": getattr(slp, field),
                    "source_sha256": sheet["sha256"],
                }
            )
    fees.sort(
        key=lambda r: (
            r["operator_mastr_number"],
            r["year"],
            r["customer_group"],
            r["voltage_level"] or 0,
        )
    )
    return fees, updated


def check_text(text: str, year: str) -> str:
    """Returns why the fees of a year cannot be read from the text of a sheet, or an
    empty string. A sheet must name the year, which catches URLs that serve the sheet
    of another year."""
    if not text.strip():
        return "the file has no text, e.g. a scan"
    if year not in text:
        return f"the sheet does not name the year {year}"
    return ""


def has_fees(sheet: dict[str, str], customer_group: str) -> bool:
    """Tells whether fees of the customer group were read from a sheet."""
    if customer_group == "rlm":
        return sheet["rlm_levels"] not in ("", "0")
    return sheet["slp"] == "1"


def coverage(
    postcodes: list[dict[str, str]], sheets: list[dict[str, str]]
) -> list[dict]:
    """Returns for each year and customer group the share of postcodes whose main
    DSO has fees.

    Args:
        postcodes: rows of data/postcode_operators.csv
        sheets: rows of data/price_sheets.csv
    """
    main_operator = {
        row["zip_code"]: row["operator_mastr_number"]
        for row in postcodes
        if row["main_operator"] == "1"
    }
    years = sorted({sheet["year"] for sheet in sheets})
    rows = []
    for year in years:
        for group in CUSTOMER_GROUPS:
            with_fees = {
                sheet["operator_mastr_number"]
                for sheet in sheets
                if sheet["year"] == year and has_fees(sheet, group)
            }
            covered = sum(1 for nr in main_operator.values() if nr in with_fees)
            share = covered / len(main_operator) if main_operator else 0
            rows.append(
                {
                    "year": year,
                    "customer_group": group,
                    "operators": len(with_fees),
                    "zip_codes": covered,
                    "zip_code_share": round(share, 4),
                }
            )
    return rows


def ranking(
    operators: list[dict[str, str]],
    sheets: list[dict[str, str]],
    year: int,
    top: int,
) -> list[dict]:
    """Returns the DSOs with the most postcodes and the state of their price sheet.

    Args:
        operators: rows of data/operators.csv
        sheets: rows of data/price_sheets.csv
        year: year of the price sheets
        top: number of DSOs
    """
    state = {s["operator_mastr_number"]: s for s in sheets if s["year"] == str(year)}
    ordered = sorted(
        operators, key=lambda o: (-int(o["main_zip_codes"]), o["operator_mastr_number"])
    )
    rows = []
    cumulative = 0.0
    for rank, operator in enumerate(ordered[:top], start=1):
        share = float(operator["main_zip_code_share"])
        cumulative += share
        sheet = state.get(operator["operator_mastr_number"])
        if sheet is None:
            status = "no sheet listed"
        elif sheet["fetch_error"] and not sheet["sha256"]:
            # e.g. "403 Client Error: Forbidden for url: ..." -> "403 Client Error: Forbidden"
            status = f"download failed: {sheet['fetch_error'].split(' for url')[0]}"
        elif sheet["read_error"]:
            status = sheet["read_error"]
        elif not any(has_fees(sheet, group) for group in CUSTOMER_GROUPS):
            status = "not readable"
        else:
            status = f"RLM: {sheet['rlm_levels'] or 0} voltage levels"
            status += ", SLP" if has_fees(sheet, "slp") else ""
        rows.append(
            {
                "rank": rank,
                "operator": operator["name"],
                "mastr_number": operator["operator_mastr_number"],
                "zip_codes": operator["main_zip_codes"],
                "share": share,
                "cumulative": cumulative,
                "status": status,
            }
        )
    return rows
