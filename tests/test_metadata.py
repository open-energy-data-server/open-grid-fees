# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later

import csv
import json
from importlib import resources
from pathlib import Path

import jsonschema
import pytest
from open_grid_fees import metadata

ROOT = Path(__file__).parents[1]
SCHEMA = json.loads(
    resources.files("oemetadata").joinpath("v2/v20/schema.json").read_text("utf-8")
)


def test_metadata_follow_oemetadata_2():
    data = metadata.build_metadata([2009, 2027])
    validator = jsonschema.Draft202012Validator(
        SCHEMA, format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER
    )
    errors = [
        f"{list(e.absolute_path)}: {e.message}" for e in validator.iter_errors(data)
    ]
    assert errors == []
    assert data["metaMetadata"]["metadataVersion"] == "OEMetadata-2.0.4"


def test_metadata_name_the_years():
    (series,) = metadata.build_metadata([2026, 2009])["resources"][0]["temporal"][
        "timeseries"
    ]
    assert series["start"].startswith("2009-01-01")
    assert series["end"].startswith("2026-12-31")


@pytest.mark.parametrize("resource", metadata.build_metadata([2026])["resources"])
def test_metadata_describe_the_columns_of_each_file(resource):
    path = ROOT / resource["path"]
    with path.open(encoding="utf-8") as file:
        header = next(csv.reader(file))
    fields = [field["name"] for field in resource["schema"]["fields"]]
    assert fields == header
    assert set(resource["schema"]["primaryKey"]) <= set(fields)


def test_the_repository_metadata_are_current():
    written = json.loads((ROOT / "data" / "metadata.json").read_text("utf-8"))
    years = [
        int(row["year"])
        for row in csv.DictReader((ROOT / "data" / "price_sheets.csv").open())
    ]
    assert written == metadata.build_metadata(years)
