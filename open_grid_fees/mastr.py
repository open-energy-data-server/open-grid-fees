# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""The DSOs and their postcodes, derived from the Marktstammdatenregister (MaStR).

The full export of the MaStR (Gesamtdatenexport, dl-de/by-2-0) lists every market
actor with its roles, and for every generation unit its postcode and the DSO of its
grid connection point. The DSOs of a postcode are counted from its solar units, which
exist in almost every postcode.

Only actors with a MaStR number of an electricity grid operator (SNB...) are read, so
no data of private persons is kept.
"""

import logging
import re
import sys
import zipfile
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from pathlib import Path

import requests
from lxml import etree

log = logging.getLogger(__name__)

EXPORT_PAGE = "https://www.marktstammdatenregister.de/MaStR/Datendownload"
EXPORT_URL = re.compile(
    r"https://download\.marktstammdatenregister\.de/Gesamtdatenexport_\d{8}_[\d.]+\.zip"
)
DSO_ROLE = "Anschlussnetzbetreiber"
DSO_NUMBER = re.compile(r"SNB\d{12}")
ZIP_CODE = re.compile(r"\d{5}")
CHUNK_SIZE = 1 << 20
REQUEST_TIMEOUT = 60

OPERATOR_COLUMNS = [
    "operator_mastr_number",
    "name",
    "bdew_code",
    "website",
    "postal_code",
    "city",
    "units",
    "zip_codes",
    "main_zip_codes",
    "main_zip_code_share",
]
POSTCODE_COLUMNS = [
    "zip_code",
    "operator_mastr_number",
    "units",
    "share",
    "main_operator",
]


def find_export_url(http: requests.Session) -> str:
    """Returns the URL of the latest full export from the MaStR download page."""
    response = http.get(EXPORT_PAGE, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    urls = sorted(set(EXPORT_URL.findall(response.text)))
    if not urls:
        raise ValueError(f"no export found on {EXPORT_PAGE}")
    return urls[-1]


def download_export(http: requests.Session, url: str, directory: Path) -> Path:
    """Downloads the export to directory in one stream, resuming a partial download.

    Returns:
        The path of the downloaded file. An existing complete file is reused.
    """
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / url.rsplit("/", 1)[-1]
    if path.exists():
        return path
    # an export is about 3 GB: keep only the one being downloaded
    for old in directory.glob("*.zip"):
        log.info("removing the old export %s", old.name)
        old.unlink()
    partial = path.with_suffix(".part")
    for old in directory.glob("*.part"):
        if old != partial:
            old.unlink()
    offset = partial.stat().st_size if partial.exists() else 0
    headers = {"Range": f"bytes={offset}-"} if offset else {}
    with http.get(
        url, headers=headers, stream=True, timeout=REQUEST_TIMEOUT
    ) as response:
        if response.status_code == 416:  # the partial file is already complete
            partial.rename(path)
            return path
        response.raise_for_status()
        resumed = response.status_code == 206
        if resumed and not response.headers.get("Content-Range", "").startswith(
            f"bytes {offset}-"
        ):
            raise ValueError("the server resumed the download at another position")
        with partial.open("ab" if resumed else "wb") as file:
            for chunk in response.iter_content(CHUNK_SIZE):
                file.write(chunk)
    partial.rename(path)
    return path


def records(
    archive: zipfile.ZipFile, table: str, tag: str, fields: Iterable[str]
) -> Iterator[dict[str, str | None]]:
    """Yields the given fields of each record of a table of the export.

    Large tables are split into files like EinheitenSolar_1.xml, ..._n.xml.
    """
    pattern = re.compile(rf"{table}(?:_(\d+))?\.xml")
    members = [m for n in archive.namelist() if (m := pattern.fullmatch(n))]
    members.sort(key=lambda m: int(m.group(1) or 0))
    fields = tuple(fields)
    for member in members:
        with archive.open(member.group(0)) as file:
            for _, element in etree.iterparse(file, tag=tag):
                yield {field: element.findtext(field) for field in fields}
                element.clear()
                while element.getprevious() is not None:
                    del element.getparent()[0]
        log.info("read %s", member.group(0))


def build_tables(archive: zipfile.ZipFile) -> tuple[list[dict], list[dict]]:
    """Returns the rows of data/operators.csv and data/postcode_operators.csv.

    operators: every DSO with the role "Anschlussnetzbetreiber" or a grid connection
    point, the number of postcodes it serves and in which it has the most units.
    postcode_operators: the DSOs of each postcode with their units and share.
    """
    bdew_codes = {}
    for role in records(
        archive,
        "MarktakteureUndRollen",
        "MarktakteurUndRolle",
        ("MarktakteurMastrNummer", "Marktrolle", "Marktpartneridentifikationsnummer"),
    ):
        number = role["MarktakteurMastrNummer"] or ""
        if role["Marktrolle"] == DSO_ROLE and DSO_NUMBER.fullmatch(number):
            bdew_codes[number] = role["Marktpartneridentifikationsnummer"] or ""

    operator_of_location = {}
    for point in records(
        archive,
        "Netzanschlusspunkte",
        "Netzanschlusspunkt",
        ("LokationMaStRNummer", "NetzbetreiberMaStRNummer"),
    ):
        number = point["NetzbetreiberMaStRNummer"] or ""
        if point["LokationMaStRNummer"] and DSO_NUMBER.fullmatch(number):
            operator_of_location.setdefault(
                point["LokationMaStRNummer"], sys.intern(number)
            )

    units: Counter[tuple[str, str]] = Counter()
    for unit in records(
        archive,
        "EinheitenSolar",
        "EinheitSolar",
        ("Postleitzahl", "LokationMaStRNummer"),
    ):
        zip_code = unit["Postleitzahl"] or ""
        operator = operator_of_location.get(unit["LokationMaStRNummer"] or "")
        if operator and ZIP_CODE.fullmatch(zip_code):
            units[(zip_code, operator)] += 1
    del operator_of_location
    if not units:
        # e.g. renamed fields in a new version of the export
        raise ValueError("no solar unit with a DSO and a postcode in the export")

    numbers = set(bdew_codes) | {operator for _, operator in units}
    actors = {
        actor["MastrNummer"]: actor
        for actor in records(
            archive,
            "Marktakteure",
            "Marktakteur",
            ("MastrNummer", "Firmenname", "Webseite", "Postleitzahl", "Ort"),
        )
        if actor["MastrNummer"] in numbers
    }
    postcodes = postcode_rows(units)
    return operator_rows(numbers, actors, bdew_codes, postcodes), postcodes


def postcode_rows(units: Counter[tuple[str, str]]) -> list[dict]:
    """Returns the DSOs of each postcode with their share of its units. The DSO with
    the most units is the main operator (the lower MaStR number on a tie)."""
    by_zip: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for (zip_code, operator), count in units.items():
        by_zip[zip_code].append((operator, count))
    rows = []
    for zip_code in sorted(by_zip):
        operators = sorted(by_zip[zip_code], key=lambda o: (-o[1], o[0]))
        total = sum(count for _, count in operators)
        for index, (operator, count) in enumerate(operators):
            rows.append(
                {
                    "zip_code": zip_code,
                    "operator_mastr_number": operator,
                    "units": count,
                    "share": round(count / total, 4),
                    "main_operator": int(index == 0),
                }
            )
    return rows


def operator_rows(
    numbers: set[str],
    actors: dict[str, dict],
    bdew_codes: dict[str, str],
    postcodes: list[dict],
) -> list[dict]:
    """Returns one row per DSO, sorted by the number of postcodes it mainly serves."""
    zip_codes: Counter[str] = Counter()
    main_zip_codes: Counter[str] = Counter()
    units: Counter[str] = Counter()
    for row in postcodes:
        zip_codes[row["operator_mastr_number"]] += 1
        main_zip_codes[row["operator_mastr_number"]] += row["main_operator"]
        units[row["operator_mastr_number"]] += row["units"]
    total = sum(main_zip_codes.values()) or 1
    rows = []
    for number in numbers:
        actor = actors.get(number, {})
        rows.append(
            {
                "operator_mastr_number": number,
                # the MaStR writes "&" as the fullwidth "＆"
                "name": (actor.get("Firmenname") or "").replace("＆", "&"),
                "bdew_code": bdew_codes.get(number, ""),
                "website": actor.get("Webseite") or "",
                "postal_code": actor.get("Postleitzahl") or "",
                "city": actor.get("Ort") or "",
                "units": units[number],
                "zip_codes": zip_codes[number],
                "main_zip_codes": main_zip_codes[number],
                "main_zip_code_share": round(main_zip_codes[number] / total, 5),
            }
        )
    rows.sort(key=lambda r: (-r["main_zip_codes"], r["operator_mastr_number"]))
    return rows
