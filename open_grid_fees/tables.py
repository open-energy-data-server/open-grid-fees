# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Reading and writing the CSV files of the dataset."""

import csv
import json
from collections.abc import Iterable
from pathlib import Path


def read_csv(path: Path) -> list[dict[str, str]]:
    """Returns the rows of a CSV file, or no rows if it does not exist."""
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def write_csv(path: Path, columns: list[str], rows: Iterable[dict]) -> None:
    """Writes rows with the given columns, with Unix line endings so that the files
    give clean diffs in git. The file is replaced only once all rows are written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(f"{path.name}.partial")
    with partial.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    partial.replace(path)


def write_json(path: Path, data: dict) -> None:
    """Writes data as indented JSON, replacing the file only once it is written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(f"{path.name}.partial")
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    partial.write_text(text, encoding="utf-8")
    partial.replace(path)
