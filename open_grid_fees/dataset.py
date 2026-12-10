# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Building the dataset from the downloaded price sheets.

The build is offline and deterministic: the same cached files give the same CSV files
with the same versions of pdfplumber and pdfminer.six.
"""

import hashlib
import logging
import re
from pathlib import Path

from open_grid_fees.extract import pdf_text
from open_grid_fees.fetch import SHEET_COLUMNS, cache_path
from open_grid_fees.parsers.common import VOLTAGE_LEVELS
from open_grid_fees.parsers.controllable import (
    FIRST_YEAR as FIRST_CONTROLLABLE_YEAR,
)
from open_grid_fees.parsers.controllable import parse_controllable_prices
from open_grid_fees.parsers.rlm import parse_rlm_prices
from open_grid_fees.parsers.slp import parse_slp_prices
from open_grid_fees.parsers.time_variable import parse_module_3_prices
from open_grid_fees.parsers.time_windows import parse_module_3_windows

log = logging.getLogger(__name__)

FEE_COLUMNS = [
    "operator_mastr_number",
    "operator_name",
    "year",
    "carrier",
    "customer_group",
    "voltage_level",
    "voltage_level_name",
    "component",
    "utilisation",
    "unit",
    "value",
    "source_sha256",
]
WINDOW_COLUMNS = [
    "operator_mastr_number",
    "operator_name",
    "year",
    "carrier",
    "quarter",
    "tariff",
    "start",
    "end",
    "source_sha256",
]
COVERAGE_COLUMNS = [
    "year",
    "carrier",
    "customer_group",
    "operators",
    "zip_codes",
    "zip_code_share",
]
CUSTOMER_GROUPS = ("rlm", "slp", "controllable")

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
# (module, component, unit)
CONTROLLABLE_FEES = (
    ("1", "module_1_discount", "EUR/a"),
    ("2", "module_2_energy_price", "ct/kWh"),
    ("3", "module_3_energy_price_high", "ct/kWh"),
    ("3", "module_3_energy_price_low", "ct/kWh"),
)


def build_fees(
    sheets: list[dict[str, str]],
    cache_dir: Path,
    previous_fees: list[dict[str, str]] = (),
    previous_windows: list[dict[str, str]] = (),
) -> tuple[list[dict], list[dict[str, str]], list[dict]]:
    """Reads the fees of all downloaded price sheets.

    Args:
        sheets: rows of data/price_sheets.csv
        cache_dir: directory of the downloaded files
        previous_fees: rows of data/grid_fees.csv from the last build
        previous_windows: rows of data/time_windows.csv from the last build

    Returns:
        The rows of data/grid_fees.csv (one per price), the rows of
        data/price_sheets.csv with the number of RLM voltage levels read and whether
        the SLP prices and § 14a modules were read, and the rows of
        data/time_windows.csv (one per window of Modul 3 and quarter). The counts stay
        empty for sheets that were never downloaded. read_error tells why nothing was
        read from a sheet, if the reason is known. If a downloaded file of a DSO and
        year is missing from the cache, its fees and windows are taken from the last
        build.
    """
    updated = []
    # (DSO, carrier, year) -> [(sheet, rlm, slp)]
    readings: dict[tuple[str, str, str], list] = {}
    missing: set[tuple[str, str, str]] = set()
    for row in sheets:
        # columns of older versions of the file are dropped, new ones added
        sheet = {column: row.get(column, "") for column in SHEET_COLUMNS}
        sheet["carrier"] = sheet["carrier"] or "electricity"
        updated.append(sheet)
        key = (sheet["operator_mastr_number"], sheet["carrier"], sheet["year"])
        if not sheet["sha256"]:
            for column in ("rlm_levels", "slp", "modules_14a", "read_error"):
                sheet[column] = ""
            continue
        content = read_cached(cache_dir, sheet["sha256"])
        if content is None:
            # keep the counts of the last build, whose fees are kept
            log.warning("%s %s: file missing", sheet["operator_name"], sheet["year"])
            missing.add(key)
            continue
        prices, slp, modules = {}, None, {}
        try:
            text = pdf_text(content)
            sheet["read_error"] = check_text(text, sheet["year"])
            if not sheet["read_error"]:
                prices = parse_rlm_prices(text)
                slp = parse_slp_prices(text)
                if slp is not None:
                    modules = read_modules(
                        text, slp.energy_price_ct_per_kwh, int(sheet["year"])
                    )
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
        sheet["modules_14a"] = "+".join(
            sorted(
                {
                    module
                    for module, component, _ in CONTROLLABLE_FEES
                    if component in modules
                }
            )
        )
        readings.setdefault(key, []).append((sheet, prices, slp, modules))

    fees, windows = [], []
    for row in previous_fees:
        fee = {column: row.get(column, "") for column in FEE_COLUMNS}
        fee["carrier"] = fee["carrier"] or "electricity"
        if (fee["operator_mastr_number"], fee["carrier"], fee["year"]) in missing:
            fees.append(fee)
    for row in previous_windows:
        window = {column: row.get(column, "") for column in WINDOW_COLUMNS}
        if (window["operator_mastr_number"], window["carrier"], window["year"]) in (
            missing
        ):
            windows.append(window)
    for key, files in readings.items():
        if key in missing:
            continue
        sheet = files[0][0]
        source = {
            "operator_mastr_number": sheet["operator_mastr_number"],
            "operator_name": sheet["operator_name"],
            "year": sheet["year"],
            "carrier": sheet["carrier"],
        }
        rlm = merge(
            [{level: (r, s["sha256"]) for level, r in p.items()} for s, p, *_ in files]
        )
        for level, (reading, sha256) in sorted(rlm.items()):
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
                        "source_sha256": sha256,
                    }
                )
        slp = merge([{"slp": (r, s["sha256"])} if r else {} for s, _, r, _ in files])
        if "slp" in slp:
            reading, sha256 = slp["slp"]
            for component, unit, field in SLP_FEES:
                fees.append(
                    {
                        **source,
                        "customer_group": "slp",
                        "voltage_level": "",
                        "voltage_level_name": "",
                        "component": component,
                        "utilisation": "",
                        "unit": unit,
                        "value": getattr(reading, field),
                        "source_sha256": sha256,
                    }
                )
        modules = merge(
            [{m: (v, s["sha256"]) for m, v in found.items()} for s, *_, found in files]
        )
        for _, component, unit in CONTROLLABLE_FEES:
            if component in modules:
                value, sha256 = modules[component]
                fees.append(
                    {
                        **source,
                        "customer_group": "controllable",
                        "voltage_level": "",
                        "voltage_level_name": "",
                        "component": component,
                        "utilisation": "",
                        "unit": unit,
                        "value": value,
                        "source_sha256": sha256,
                    }
                )
        if "module_3_windows" in modules:
            reading, sha256 = modules["module_3_windows"]
            windows += window_rows(source, reading, sha256)
    windows.sort(
        key=lambda r: (
            r["operator_mastr_number"],
            str(r["year"]),
            r["carrier"],
            int(r["quarter"]),
            r["tariff"],
            r["start"],
        )
    )
    fees.sort(
        key=lambda r: (
            r["operator_mastr_number"],
            str(r["year"]),
            r["carrier"],
            r["customer_group"],
            int(r["voltage_level"] or 0),
        )
    )
    return fees, updated, windows


def clock(minutes: int, end: bool = False) -> str:
    """Returns a time of day as HH:MM; a window ending at midnight ends at 24:00."""
    if end and minutes == 0:
        return "24:00"
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def window_rows(source: dict, reading, sha256: str) -> list[dict]:
    """Returns the rows of data/time_windows.csv of the windows of a sheet."""
    return [
        {
            **source,
            "quarter": quarter,
            "tariff": tariff,
            "start": clock(start),
            "end": clock(end, end=True),
            "source_sha256": sha256,
        }
        for quarter in reading.quarters
        for tariff, spans in (("high", reading.high), ("low", reading.low))
        for start, end in spans
    ]


def read_cached(cache_dir: Path, sha256: str) -> bytes | None:
    """Returns a downloaded file, or None if it is missing or damaged."""
    path = cache_path(cache_dir, sha256)
    if not path.exists():
        return None
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != sha256:
        log.warning("damaged file in the cache: %s", path)
        return None
    return content


def read_modules(text: str, slp_energy_price: float, year: int) -> dict:
    """Returns the fees of the § 14a modules of a sheet by their component, and the
    windows of Modul 3 as module_3_windows."""
    modules = {}
    controllable = parse_controllable_prices(text, slp_energy_price, year)
    if controllable is not None:
        modules["module_1_discount"] = controllable.module_1_discount_eur_per_year
        modules["module_2_energy_price"] = controllable.module_2_energy_price_ct_per_kwh
    module_3 = parse_module_3_prices(text, slp_energy_price, year)
    if module_3 is not None:
        modules["module_3_energy_price_high"] = module_3.high_ct_per_kwh
        modules["module_3_energy_price_low"] = module_3.low_ct_per_kwh
        # the windows only where the prices of Modul 3 were read
        modules["module_3_windows"] = parse_module_3_windows(text, year)
    return {
        component: value for component, value in modules.items() if value is not None
    }


def merge(files: list[dict]) -> dict:
    """Merges the readings of the files of one DSO and year, each a dict of
    key -> (reading, sha256). A key read from several files with different readings
    is dropped, as it is unclear which one applies."""
    merged: dict = {}
    conflicts = set()
    for readings in files:
        for key, (reading, sha256) in readings.items():
            if key in merged and merged[key][0] != reading:
                conflicts.add(key)
            merged.setdefault(key, (reading, sha256))
    for key in conflicts:
        log.warning("files of one year disagree on %s, dropped", key)
        del merged[key]
    return merged


# a start of validity such as "01.01.2026" or "1. Januar 2026"
VALID_FROM = re.compile(
    r"(?<![\d.])(?:0?1\.\s?0?1\.\s?|1\.\s*Januar\s*)(\d{4})\b", re.I
)


def check_text(text: str, year: str) -> str:
    """Returns why the fees of a year cannot be read from the text of a sheet, or an
    empty string.

    A sheet must name the year, and it must not name the 1 January of the following
    year without naming the 1 January of its own. This catches a URL that serves the
    sheet of an earlier year or, mostly, of the following year. It is no proof: a
    sheet often names other years, e.g. the start of a rule in 2024."""
    if not text.strip():
        return "the file has no text, e.g. a scan"
    if year not in text:
        return f"the sheet does not name the year {year}"
    starts = set(VALID_FROM.findall(text))
    if str(int(year) + 1) in starts and year not in starts:
        return f"the sheet is valid from 1 January {int(year) + 1}"
    return ""


def has_fees(sheet: dict[str, str], customer_group: str) -> bool:
    """Tells whether fees of the customer group were read from a sheet."""
    if customer_group == "rlm":
        return sheet["rlm_levels"] not in ("", "0")
    if customer_group == "controllable":
        return bool(sheet.get("modules_14a"))
    return sheet["slp"] == "1"


def coverage(
    postcodes: list[dict[str, str]], sheets: list[dict[str, str]]
) -> list[dict]:
    """Returns for each year and customer group the share of postcodes whose main
    electricity DSO has fees.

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
            if group == "controllable" and int(year) < FIRST_CONTROLLABLE_YEAR:
                continue
            with_fees = {
                sheet["operator_mastr_number"]
                for sheet in sheets
                if sheet["year"] == year
                and sheet.get("carrier", "electricity") in ("", "electricity")
                and has_fees(sheet, group)
            }
            covered = sum(1 for nr in main_operator.values() if nr in with_fees)
            share = covered / len(main_operator) if main_operator else 0
            rows.append(
                {
                    "year": year,
                    "carrier": "electricity",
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
    state: dict[str, list[dict[str, str]]] = {}
    for sheet in sheets:
        if sheet["year"] == str(year):
            state.setdefault(sheet["operator_mastr_number"], []).append(sheet)
    ordered = sorted(
        operators, key=lambda o: (-int(o["main_zip_codes"]), o["operator_mastr_number"])
    )
    rows = []
    cumulative = 0.0
    for rank, operator in enumerate(ordered[:top], start=1):
        share = float(operator["main_zip_code_share"])
        cumulative += share
        status = sheet_status(state.get(operator["operator_mastr_number"], []))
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


def sheet_status(files: list[dict[str, str]]) -> str:
    """Describes what was read from the files of one DSO and year."""
    if not files:
        return "no sheet listed"
    if any(has_fees(f, group) for f in files for group in CUSTOMER_GROUPS):
        levels = sum(int(f["rlm_levels"] or 0) for f in files)
        status = f"RLM: {levels} voltage levels"
        if any(has_fees(f, "slp") for f in files):
            status += ", SLP"
        if any(has_fees(f, "controllable") for f in files):
            status += ", § 14a"
        return status
    for f in files:
        if f["fetch_error"] and not f["sha256"]:
            # e.g. "403 Client Error: Forbidden for url: ..." -> "403 Client Error: Forbidden"
            return f"download failed: {f['fetch_error'].split(' for url')[0]}"
    for f in files:
        if f["read_error"]:
            return f["read_error"]
    return "not readable"
