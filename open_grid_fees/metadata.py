# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Metadata of the dataset in the Open Energy Metadata standard (OEMetadata 2.0).

The metadata describe every file and column, link them to the Open Energy Ontology
(OEO) and state the licences and sources, so that the dataset can be published on the
Open Energy Platform and found by tools that read OEMetadata.
"""

from open_grid_fees import mastr
from open_grid_fees.dataset import COVERAGE_COLUMNS, FEE_COLUMNS, WINDOW_COLUMNS
from open_grid_fees.fetch import SHEET_COLUMNS

METADATA_VERSION = "OEMetadata-2.0.4"
CONTEXT = (
    "https://raw.githubusercontent.com/OpenEnergyPlatform/oemetadata/production/"
    "oemetadata/latest/context.json"
)
REPOSITORY = "https://github.com/open-energy-data-server/open-grid-fees"
OEO = "https://openenergyplatform.org/ontology/oeo/"
YEAR = {"name": "year", "@id": "http://purl.obolibrary.org/obo/UO_0000036"}
GERMANY = {"name": "Germany", "@id": "https://www.wikidata.org/wiki/Q183"}
CONTACT = "sejdija@fh-aachen.de"


def oeo(name: str, number: str) -> dict:
    return {"name": name, "@id": f"{OEO}OEO_{number}"}


FEE = oeo("fee", "00020126")
ELECTRICITY_PRICE = oeo("electricity price", "00020117")
DISTRIBUTION_GRID = oeo("distribution grid", "00110020")
VOLTAGE_LEVEL = oeo("electricity grid voltage level", "00410060")
ENERGY_CARRIER = oeo("energy carrier", "00020039")
ELECTRICAL_ENERGY = oeo("electrical energy", "00000139")
CONSUMER = oeo("consumer", "00000105")
FULL_LOAD_HOURS = oeo("full load hours", "00140144")
MONETARY_VALUE = oeo("monetary value", "00040003")
FRACTION = oeo("fraction value", "00140127")
SOLAR_POWER_UNIT = oeo("solar power unit", "00000034")
ORGANISATION = oeo("organisation", "00030022")
IDENTIFIER = oeo("unique individual identifier", "00010037")

LICENSES = {
    "CC-BY-4.0": {
        "name": "CC-BY-4.0",
        "title": "Creative Commons Attribution 4.0 International",
        "path": "https://creativecommons.org/licenses/by/4.0/legalcode",
        "instruction": "You are free to share and change, but you must attribute.",
        "attribution": "© Open Grid Fees Contributors",
        "copyrightStatement": f"{REPOSITORY}#licences-and-citation",
    },
    "DL-DE-BY-2.0": {
        "name": "DL-DE-BY-2.0",
        "title": "Datenlizenz Deutschland – Namensnennung – Version 2.0",
        "path": "https://www.govdata.de/dl-de/by-2-0",
        "instruction": "You are free to share and change, but you must attribute "
        "the source and state changes.",
        "attribution": "© Bundesnetzagentur, Marktstammdatenregister "
        "(www.marktstammdatenregister.de); modified: selected fields, aggregated "
        "per DSO and postcode",
        "copyrightStatement": "https://www.marktstammdatenregister.de/MaStR/Datendownload",
    },
}
METADATA_LICENSE = {
    "name": "CC0-1.0",
    "title": "Creative Commons Zero v1.0 Universal",
    "path": "https://creativecommons.org/publicdomain/zero/1.0",
}

PRICE_SHEETS = {
    "title": "Price sheets (Preisblätter) of the German electricity DSOs",
    "authors": ["the DSOs listed in price_sheets.csv"],
    "description": "Grid fees published by each DSO under § 20 (1) and § 21 (4) "
    "EnWG. price_sheets.csv names the URL and SHA-256 of each sheet; the sheet of "
    "the DSO is binding.",
    "publicationYear": None,
    "path": f"{REPOSITORY}/blob/main/data/price_sheets.csv",
    "sourceLicenses": [],
}
MASTR = {
    "title": "Marktstammdatenregister (MaStR), full export",
    "authors": ["Bundesnetzagentur"],
    "description": "The register of the German electricity and gas market: grid "
    "operators, grid connection points and solar units with their postcodes.",
    "publicationYear": None,
    "path": "https://www.marktstammdatenregister.de/MaStR/Datendownload",
    "sourceLicenses": [LICENSES["DL-DE-BY-2.0"]],
}

CONTRIBUTORS = [
    {
        "title": "Jonathan Sejdija",
        "path": "https://orcid.org/0009-0009-3615-4160",
        "organization": "FH Aachen University of Applied Sciences",
        "roles": ["DataCollector", "DataCurator", "ContactPerson"],
        "date": None,
        "object": "data and metadata",
        "comment": None,
    },
    {
        "title": "Open Grid Fees Contributors",
        "path": f"{REPOSITORY}/graphs/contributors",
        "organization": None,
        "roles": ["DataCollector"],
        "date": None,
        "object": "data",
        "comment": None,
    },
]

# columns of more than one file with the same meaning
COMMON_FIELDS = {
    "operator_mastr_number": (
        "text",
        False,
        None,
        "MaStR number of the DSO (SNB...)",
        [IDENTIFIER, DISTRIBUTION_GRID],
    ),
    "operator_name": ("text", False, None, "name of the DSO", [ORGANISATION]),
    "year": ("integer", False, None, "year the fees apply to", [YEAR]),
    "carrier": (
        "text",
        False,
        None,
        "energy carrier of the grid: electricity",
        [ENERGY_CARRIER],
    ),
    "customer_group": (
        "text",
        False,
        None,
        "rlm: consumers with load profile metering; slp: consumers with a "
        "standard load profile (households, small businesses); controllable: "
        "controllable consumption devices under § 14a EnWG (heat pumps, "
        "wallboxes)",
        [CONSUMER],
    ),
    "zip_code": ("text", False, None, "postcode", []),
}

# (type, nullable, unit, description, is about) per file and column
FIELDS = {
    "grid_fees": {
        "voltage_level": (
            "integer",
            True,
            None,
            "1 = HöS, 2 = HöS/HS, 3 = HS, 4 = HS/MS, 5 = MS, 6 = MS/NS, 7 = NS; "
            "empty for slp",
            [VOLTAGE_LEVEL],
        ),
        "voltage_level_name": (
            "text",
            True,
            None,
            "short name of the voltage level, e.g. MS/NS",
            [VOLTAGE_LEVEL],
        ),
        "component": (
            "text",
            False,
            None,
            "power_price, energy_price, base_price (slp), module_1_discount or "
            "module_2_energy_price, module_3_energy_price_high or "
            "module_3_energy_price_low (controllable)",
            [FEE],
        ),
        "utilisation": (
            "text",
            True,
            None,
            "annual utilisation time: below_2500h or from_2500h; empty for slp",
            [FULL_LOAD_HOURS],
        ),
        "unit": (
            "text",
            False,
            None,
            "EUR/kW/a (power price), ct/kWh (energy prices) or EUR/a (base price, "
            "discount)",
            [],
        ),
        "value": (
            "decimal",
            False,
            "see unit",
            "net price, without surcharges, concession fees, metering and taxes",
            [FEE, ELECTRICITY_PRICE],
        ),
        "source_sha256": (
            "text",
            False,
            None,
            "SHA-256 of the price sheet, see price_sheets.csv",
            [IDENTIFIER],
        ),
    },
    "time_windows": {
        "quarter": (
            "integer",
            False,
            None,
            "quarter of the year in which the window applies: 1 to 4",
            [],
        ),
        "tariff": (
            "text",
            False,
            None,
            "high: the high energy price of Modul 3 applies in the window; low: the "
            "low one. The standard tariff applies at all other times of the quarter",
            [],
        ),
        "start": ("text", False, None, "start of the window, HH:MM local time", []),
        "end": (
            "text",
            False,
            None,
            "end of the window, HH:MM local time, excluded; 24:00 is midnight. A "
            "window ending before its start runs over midnight",
            [],
        ),
        "source_sha256": (
            "text",
            False,
            None,
            "SHA-256 of the price sheet, see price_sheets.csv",
            [IDENTIFIER],
        ),
    },
    "price_sheets": {
        "url": ("text", False, None, "URL of the price sheet", []),
        "sha256": (
            "text",
            True,
            None,
            "SHA-256 of the downloaded file, empty if it was never downloaded",
            [IDENTIFIER],
        ),
        "fetched_at": (
            "datetime",
            True,
            None,
            "when this file was first downloaded (UTC)",
            [],
        ),
        "fetch_error": ("text", True, None, "error of the last download", []),
        "rlm_levels": (
            "integer",
            True,
            None,
            "number of RLM voltage levels read",
            [VOLTAGE_LEVEL],
        ),
        "slp": ("integer", True, None, "1: the SLP prices were read, 0: not", []),
        "modules_14a": (
            "text",
            True,
            None,
            "modules of § 14a EnWG read, e.g. 1+2+3",
            [],
        ),
        "read_error": (
            "text",
            True,
            None,
            "why nothing was read, if known",
            [],
        ),
    },
    "coverage": {
        "operators": (
            "integer",
            False,
            None,
            "DSOs with fees of the customer group for the year",
            [],
        ),
        "zip_codes": (
            "integer",
            False,
            None,
            "postcodes whose main DSO has fees",
            [],
        ),
        "zip_code_share": (
            "decimal",
            False,
            None,
            "share of all postcodes in postcode_operators.csv",
            [FRACTION],
        ),
    },
    "operators": {
        "name": ("text", False, None, "name of the DSO", [ORGANISATION]),
        "bdew_code": (
            "text",
            True,
            None,
            "market partner ID (BDEW code) of the role Anschlussnetzbetreiber",
            [IDENTIFIER],
        ),
        "website": ("text", True, None, "website from the MaStR", []),
        "postal_code": ("text", True, None, "postcode of the DSO's address", []),
        "city": ("text", True, None, "city of the DSO's address", []),
        "units": (
            "integer",
            False,
            None,
            "solar units connected to the DSO",
            [SOLAR_POWER_UNIT],
        ),
        "zip_codes": (
            "integer",
            False,
            None,
            "postcodes with at least one of these units",
            [],
        ),
        "main_zip_codes": (
            "integer",
            False,
            None,
            "postcodes in which the DSO has the most units",
            [],
        ),
        "main_zip_code_share": (
            "decimal",
            False,
            None,
            "main_zip_codes / all postcodes",
            [FRACTION],
        ),
    },
    "postcode_operators": {
        "units": (
            "integer",
            False,
            None,
            "solar units of the postcode connected to the DSO",
            [SOLAR_POWER_UNIT],
        ),
        "share": (
            "decimal",
            False,
            None,
            "units / all units of the postcode",
            [FRACTION],
        ),
        "main_operator": (
            "integer",
            False,
            None,
            "1 for the DSO with the most units (the lower MaStR number on a tie)",
            [],
        ),
    },
}

VOLTAGE_LEVELS = [
    ("1", "extra high electricity grid voltage level", "00410054"),
    ("2", "transformation extra high to high voltage", None),
    ("3", "high electricity grid voltage level", "00410053"),
    ("4", "transformation high to medium voltage", None),
    ("5", "medium electricity grid voltage level", "00410052"),
    ("6", "transformation medium to low voltage", None),
    ("7", "low electricity grid voltage level", "00410051"),
]
VALUE_REFERENCES = {
    "voltage_level": [
        {"value": value, "name": name, "@id": f"{OEO}OEO_{number}" if number else None}
        for value, name, number in VOLTAGE_LEVELS
    ],
    "carrier": [{"value": "electricity", **ELECTRICAL_ENERGY}],
}

# (name, title, description, columns, primary key, licences, sources, resolution)
RESOURCES = [
    (
        "grid_fees",
        "Grid fees of German electricity DSOs",
        "One row per price: DSO, year, carrier, customer group, voltage level, "
        "component, unit and net value, read from the price sheets of the DSOs.",
        FEE_COLUMNS,
        [
            "operator_mastr_number",
            "year",
            "carrier",
            "customer_group",
            "voltage_level",
            "component",
            "utilisation",
        ],
        ["CC-BY-4.0"],
        [PRICE_SHEETS],
        "DSO",
    ),
    (
        "price_sheets",
        "Price sheets of German electricity DSOs",
        "Each listed price sheet with URL, SHA-256 and which fees were read.",
        SHEET_COLUMNS,
        ["operator_mastr_number", "year", "carrier", "url"],
        ["CC-BY-4.0"],
        [PRICE_SHEETS],
        "DSO",
    ),
    (
        "time_windows",
        "Time windows of the time-variable grid fees (§ 14a EnWG, Modul 3)",
        "One row per daily window of the high or low tariff of Modul 3 and quarter, "
        "read from the price sheets of the DSOs.",
        WINDOW_COLUMNS,
        ["operator_mastr_number", "year", "carrier", "quarter", "tariff", "start"],
        ["CC-BY-4.0"],
        [PRICE_SHEETS],
        "DSO",
    ),
    (
        "coverage",
        "Coverage of the grid fees",
        "Share of the postcodes whose main DSO has fees, per year and customer group.",
        COVERAGE_COLUMNS,
        ["year", "carrier", "customer_group"],
        ["CC-BY-4.0", "DL-DE-BY-2.0"],
        [PRICE_SHEETS, MASTR],
        "Germany",
    ),
    (
        "operators",
        "German electricity DSOs",
        "Every electricity DSO in the MaStR with its postcodes, counted from the "
        "grid connection points of the solar units.",
        mastr.OPERATOR_COLUMNS,
        ["operator_mastr_number"],
        ["DL-DE-BY-2.0"],
        [MASTR],
        "DSO",
    ),
    (
        "postcode_operators",
        "DSOs of each German postcode",
        "The DSOs of each postcode and their share of its solar units.",
        mastr.POSTCODE_COLUMNS,
        ["zip_code", "operator_mastr_number"],
        ["DL-DE-BY-2.0"],
        [MASTR],
        "postcode",
    ),
]
FOREIGN_KEYS = {
    "grid_fees": [
        {
            "fields": ["source_sha256"],
            "reference": {"resource": "price_sheets", "fields": ["sha256"]},
        }
    ],
    "time_windows": [
        {
            "fields": ["source_sha256"],
            "reference": {"resource": "price_sheets", "fields": ["sha256"]},
        }
    ],
    "postcode_operators": [
        {
            "fields": ["operator_mastr_number"],
            "reference": {
                "resource": "operators",
                "fields": ["operator_mastr_number"],
            },
        }
    ],
}


def field(resource: str, column: str) -> dict:
    spec = FIELDS[resource].get(column) or COMMON_FIELDS[column]
    kind, nullable, unit, description, about = spec
    return {
        "name": column,
        "description": description,
        "type": kind,
        "nullable": nullable,
        "unit": unit,
        "isAbout": about,
        "valueReference": VALUE_REFERENCES.get(column, []),
    }


def build_metadata(years: list[int]) -> dict:
    """Returns the metadata of the dataset.

    Args:
        years: the years with listed price sheets
    """
    first, last = (min(years), max(years)) if years else (None, None)
    timeseries = [
        {
            "start": f"{first}-01-01T00:00:00+01:00" if first else None,
            "end": f"{last}-12-31T23:59:59+01:00" if last else None,
            "resolutionValue": "1",
            "resolutionUnit": "a",
            "alignment": None,
            "aggregationType": None,
        }
    ]
    resources = []
    for name, title, description, columns, key, licenses, sources, unit in RESOURCES:
        resources.append(
            {
                "@id": f"{REPOSITORY}/blob/main/data/{name}.csv",
                "name": name,
                "topics": [],
                "title": title,
                "path": f"data/{name}.csv",
                "description": description,
                "languages": ["en-GB"],
                "subject": [FEE, DISTRIBUTION_GRID],
                "keywords": [
                    "grid fees",
                    "Netzentgelte",
                    "electricity",
                    "distribution system operators",
                    "Germany",
                ],
                "publicationDate": None,
                "context": {
                    "title": "Open Grid Fees",
                    "homepage": REPOSITORY,
                    "documentation": f"{REPOSITORY}/blob/main/docs/data.md",
                    "sourceCode": REPOSITORY,
                    "publisher": None,
                    "publisherLogo": None,
                    "contact": CONTACT,
                    "fundingAgency": None,
                    "fundingAgencyLogo": None,
                    "grantNo": None,
                },
                "spatial": {
                    "location": {
                        "address": None,
                        "@id": None,
                        "latitude": None,
                        "longitude": None,
                    },
                    "extent": {
                        **GERMANY,
                        "resolutionValue": None,
                        "resolutionUnit": unit,
                        "boundingBox": [5.87, 47.27, 15.04, 55.06],
                        "crs": "EPSG:4326",
                    },
                },
                "temporal": {"referenceDate": None, "timeseries": timeseries},
                "sources": sources,
                "licenses": [LICENSES[license] for license in licenses],
                "contributors": CONTRIBUTORS,
                "type": "table",
                "format": "CSV",
                "encoding": "UTF-8",
                "schema": {
                    "fields": [field(name, column) for column in columns],
                    "primaryKey": key,
                    "foreignKeys": FOREIGN_KEYS.get(name, []),
                },
                "dialect": {"delimiter": ",", "decimalSeparator": "."},
                "review": {"path": None, "badge": None},
            }
        )
    return {
        "@context": CONTEXT,
        "name": "open_grid_fees",
        "title": "Open Grid Fees: grid fees of German electricity distribution "
        "system operators",
        "description": "Grid fees (Netzentgelte) of German electricity distribution "
        "system operators, read from their price sheets, and the DSOs of each "
        "postcode, derived from the Marktstammdatenregister.",
        "@id": None,
        "resources": resources,
        "metaMetadata": {
            "metadataVersion": METADATA_VERSION,
            "metadataLicense": METADATA_LICENSE,
        },
    }
