# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Downloading the price sheets into a local cache."""

import hashlib
import logging
import time
from datetime import UTC, datetime
from pathlib import Path

import requests

from open_grid_fees import __version__
from open_grid_fees.sources import PriceSheet

log = logging.getLogger(__name__)

USER_AGENT = f"open-grid-fees/{__version__}"
REQUEST_TIMEOUT = 60
REQUEST_PAUSE = 1
NOT_IMPORTED = "not imported yet: the DSO blocks automated downloads"
# price sheets have up to a few MB; larger responses are no price sheet
MAX_FILE_BYTES = 50_000_000
SHEET_COLUMNS = [
    "operator_mastr_number",
    "operator_name",
    "year",
    "carrier",
    "url",
    "sha256",
    "fetched_at",
    "fetch_error",
    "rlm_levels",
    "slp",
    "modules_14a",
    "read_error",
]


def session() -> requests.Session:
    http = requests.Session()
    http.headers["User-Agent"] = USER_AGENT
    return http


def cache_path(cache_dir: Path, sha256: str) -> Path:
    return cache_dir / f"{sha256}.pdf"


def fetch_sheets(
    sheets: list[PriceSheet],
    state: list[dict[str, str]],
    cache_dir: Path,
    http: requests.Session,
    current_year: int,
) -> list[dict[str, str]]:
    """Downloads the listed price sheets into cache_dir, named by their SHA-256.

    Sheets of past years are final and downloaded only if their URL changed or the
    file is missing from the cache. Sheets of the current and later years are
    downloaded on every run, as the DSOs replace preliminary fees. Sheets imported
    by hand (manual) are never downloaded; their rows are kept as imported.

    Args:
        sheets: the listed price sheets
        state: the rows of data/price_sheets.csv from the last run
        cache_dir: directory of the downloaded files
        http: session for the downloads
        current_year: year from which sheets are downloaded again

    Returns:
        The new rows of data/price_sheets.csv, one per listed file. A failed download
        keeps the file of the last run if the URL is unchanged and names the error,
        even if the file is missing from the cache, so that `build` keeps its fees.
    """
    previous = {
        (row["operator_mastr_number"], row["year"], row["url"]): row for row in state
    }
    rows = []
    for sheet in sheets:
        last = previous.get(
            (sheet.operator_mastr_number, str(sheet.year), sheet.url), {}
        )
        # columns of older versions of the file are dropped, new ones added
        row = {column: last.get(column, "") for column in SHEET_COLUMNS}
        row["operator_mastr_number"] = sheet.operator_mastr_number
        row["operator_name"] = sheet.operator_name
        row["year"] = str(sheet.year)
        row["carrier"] = sheet.carrier
        row["url"] = sheet.url
        if sheet.manual:
            row["fetch_error"] = "" if row["sha256"] else NOT_IMPORTED
            rows.append(row)
            continue
        cached = bool(row["sha256"]) and cache_path(cache_dir, row["sha256"]).exists()
        if cached and sheet.year < current_year:
            rows.append(row)
            continue
        row["fetch_error"] = ""
        try:
            content = download(http, sheet.url)
        except (requests.RequestException, ValueError) as error:
            log.warning("%s %s: %s", sheet.operator_name, sheet.year, error)
            row["fetch_error"] = str(error)[:200]
        else:
            sha256 = hashlib.sha256(content).hexdigest()
            store(cache_dir, sha256, content)
            if sha256 != row["sha256"]:
                row["fetched_at"] = datetime.now(UTC).isoformat(timespec="seconds")
            row["sha256"] = sha256
            log.info("%s %s: %s", sheet.operator_name, sheet.year, sha256[:12])
        rows.append(row)
        time.sleep(REQUEST_PAUSE)
    return rows


def import_sheet(
    sheet: PriceSheet, content: bytes, state: list[dict[str, str]], cache_dir: Path
) -> list[dict[str, str]]:
    """Stores a price sheet downloaded by hand in the cache and returns the rows of
    data/price_sheets.csv with the row of the sheet updated (or added).

    Raises:
        ValueError: if the content is no PDF
    """
    if not content.startswith(b"%PDF"):
        raise ValueError("the file is no PDF")
    sha256 = hashlib.sha256(content).hexdigest()
    store(cache_dir, sha256, content)
    rows = [{column: r.get(column, "") for column in SHEET_COLUMNS} for r in state]
    key = (sheet.operator_mastr_number, str(sheet.year), sheet.url)
    row = next(
        (r for r in rows if (r["operator_mastr_number"], r["year"], r["url"]) == key),
        None,
    )
    if row is None:
        row = dict.fromkeys(SHEET_COLUMNS, "")
        row.update(
            operator_mastr_number=sheet.operator_mastr_number,
            operator_name=sheet.operator_name,
            year=str(sheet.year),
            carrier=sheet.carrier,
            url=sheet.url,
        )
        rows.append(row)
    if row["sha256"] != sha256:
        row["fetched_at"] = datetime.now(UTC).isoformat(timespec="seconds")
    row["sha256"] = sha256
    row["fetch_error"] = ""
    return rows


def store(cache_dir: Path, sha256: str, content: bytes) -> None:
    """Writes a file into the cache. The file appears complete or not at all."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    path = cache_path(cache_dir, sha256)
    part = path.with_suffix(".part")
    part.write_bytes(content)
    part.replace(path)


def download(http: requests.Session, url: str) -> bytes:
    """Returns the PDF at url.

    Raises:
        requests.RequestException: if the download fails
        ValueError: if the response is no PDF, e.g. a bot protection page, or larger
            than MAX_FILE_BYTES
    """
    with http.get(url, timeout=REQUEST_TIMEOUT, stream=True) as response:
        response.raise_for_status()
        content = b""
        for chunk in response.iter_content(chunk_size=1 << 16):
            content += chunk
            if len(content) > MAX_FILE_BYTES:
                raise ValueError(f"larger than {MAX_FILE_BYTES} bytes")
        if not content.startswith(b"%PDF"):
            content_type = response.headers.get("Content-Type", "unknown")
            raise ValueError(f"no PDF but {content_type}")
    return content
