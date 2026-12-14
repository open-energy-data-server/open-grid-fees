# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Command line interface: open-grid-fees <command>."""

import argparse
import logging
import os
import sys
import zipfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from open_grid_fees import dataset, fetch, mastr, metadata, zenodo
from open_grid_fees.sources import SourceError, load_price_sheets
from open_grid_fees.tables import read_csv, write_csv, write_json

log = logging.getLogger("open_grid_fees")


@dataclass(frozen=True)
class Paths:
    """Files of the repository, relative to its root."""

    root: Path

    @property
    def sources(self) -> Path:
        return self.root / "sources" / "price_sheets.yml"

    @property
    def cache(self) -> Path:
        return self.root / "cache"

    def data(self, name: str) -> Path:
        return self.root / "data" / f"{name}.csv"


def cmd_mastr(paths: Paths, args: argparse.Namespace) -> None:
    export = args.export
    if export is not None and export.startswith("http://"):
        raise SystemExit("the MaStR export must be downloaded with https://")
    if export is None or export.startswith("https://"):
        http = fetch.session()
        url = export or mastr.find_export_url(http)
        log.info("downloading %s", url)
        export = mastr.download_export(http, url, paths.cache / "mastr")
    with zipfile.ZipFile(export) as archive:
        operators, postcodes = mastr.build_tables(archive)
    write_csv(paths.data("operators"), mastr.OPERATOR_COLUMNS, operators)
    write_csv(paths.data("postcode_operators"), mastr.POSTCODE_COLUMNS, postcodes)
    log.info(
        "%d DSOs, %d postcodes", len(operators), len({r["zip_code"] for r in postcodes})
    )


def cmd_fetch(paths: Paths, args: argparse.Namespace) -> None:
    sheets = load_price_sheets(paths.sources)
    rows = fetch.fetch_sheets(
        sheets,
        read_csv(paths.data("price_sheets")),
        paths.cache,
        fetch.session(),
        current_year=datetime.now(UTC).year,
    )
    write_csv(paths.data("price_sheets"), fetch.SHEET_COLUMNS, rows)
    failed = [r for r in rows if r["fetch_error"]]
    log.info("%d price sheets, %d failed", len(rows), len(failed))


def cmd_import(paths: Paths, args: argparse.Namespace) -> None:
    listed = [s for s in load_price_sheets(paths.sources) if s.url == args.url]
    if not listed:
        raise SystemExit(f"{args.url} is not listed in sources/price_sheets.yml")
    sheet = listed[0]
    if not sheet.manual:
        log.warning("%s is not marked manual; fetch will download it", sheet.url)
    try:
        rows = fetch.import_sheet(
            sheet,
            args.file.read_bytes(),
            read_csv(paths.data("price_sheets")),
            paths.cache,
        )
    except ValueError as error:
        raise SystemExit(f"{args.file}: {error}") from error
    order = {
        (s.operator_mastr_number, str(s.year), s.url): i
        for i, s in enumerate(load_price_sheets(paths.sources))
    }
    rows.sort(
        key=lambda r: order.get(
            (r["operator_mastr_number"], r["year"], r["url"]), len(order)
        )
    )
    write_csv(paths.data("price_sheets"), fetch.SHEET_COLUMNS, rows)
    log.info("%s %s imported; run build to read it", sheet.operator_name, sheet.year)


def cmd_build(paths: Paths, args: argparse.Namespace) -> None:
    fees, sheets, windows = dataset.build_fees(
        read_csv(paths.data("price_sheets")),
        paths.cache,
        read_csv(paths.data("grid_fees")),
        read_csv(paths.data("time_windows")),
    )
    write_csv(paths.data("grid_fees"), dataset.FEE_COLUMNS, fees)
    write_csv(paths.data("time_windows"), dataset.WINDOW_COLUMNS, windows)
    write_csv(paths.data("price_sheets"), fetch.SHEET_COLUMNS, sheets)
    coverage = dataset.coverage(read_csv(paths.data("postcode_operators")), sheets)
    write_csv(paths.data("coverage"), dataset.COVERAGE_COLUMNS, coverage)
    years = sorted({int(sheet["year"]) for sheet in sheets})
    write_json(paths.root / "data" / "metadata.json", metadata.build_metadata(years))
    for row in coverage:
        log.info(
            "%s %s: %s DSOs, %.1f %% of the postcodes",
            row["year"],
            row["customer_group"].upper(),
            row["operators"],
            100 * row["zip_code_share"],
        )


def cmd_check(paths: Paths, args: argparse.Namespace) -> None:
    sheets = load_price_sheets(paths.sources)
    operators = {r["operator_mastr_number"] for r in read_csv(paths.data("operators"))}
    if not operators:
        log.warning("no data/operators.csv, the MaStR numbers are not checked")
    unknown = sorted(
        {s.operator_mastr_number for s in sheets} - operators if operators else set()
    )
    if unknown:
        raise SourceError(f"not a DSO in data/operators.csv: {', '.join(unknown)}")
    log.info("%d price sheets are valid", len(sheets))


def cmd_ranking(paths: Paths, args: argparse.Namespace) -> None:
    rows = dataset.ranking(
        read_csv(paths.data("operators")),
        read_csv(paths.data("price_sheets")),
        args.year,
        args.top,
    )
    print("| # | DSO | MaStR number | postcodes | share | cumulative | status |")
    print("|---:|---|---|---:|---:|---:|---|")
    for r in rows:
        print(
            f"| {r['rank']} | {r['operator']} | {r['mastr_number']} | {r['zip_codes']} "
            f"| {100 * r['share']:.1f} % | {100 * r['cumulative']:.1f} % | {r['status']} |"
        )


def cmd_zenodo(paths: Paths, args: argparse.Namespace) -> None:
    token = os.environ.get("ZENODO_TOKEN")
    if not token:
        raise SystemExit("set ZENODO_TOKEN to a token with deposit:write and actions")
    base = zenodo.SANDBOX if args.sandbox else zenodo.ZENODO
    try:
        deposition = zenodo.release(
            zenodo.Zenodo(token, base),
            paths.root,
            args.version.removeprefix("v"),
            args.date or datetime.now(UTC).date().isoformat(),
            concept_id=args.concept,
            community=args.community,
            publish=args.publish,
        )
    except zenodo.ZenodoError as error:
        raise SystemExit(str(error)) from error
    state = "published" if args.publish else "draft, review and publish it on Zenodo"
    log.info("%s: %s", state, deposition["links"].get("html", deposition["id"]))
    if deposition.get("doi"):
        log.info(
            "DOI %s, concept DOI %s", deposition["doi"], deposition.get("conceptdoi")
        )
    log.info("concept record id: %s", deposition.get("conceptrecid"))


def parser() -> argparse.ArgumentParser:
    main_parser = argparse.ArgumentParser(
        prog="open-grid-fees",
        description="Builds the open dataset of German electricity grid fees.",
    )
    main_parser.add_argument(
        "--root", type=Path, default=Path("."), help="repository root (default: .)"
    )
    main_parser.add_argument("-v", "--verbose", action="store_true")
    commands = main_parser.add_subparsers(dest="command", required=True)

    command = commands.add_parser(
        "mastr", help="derive the DSOs and their postcodes from the MaStR export"
    )
    command.add_argument(
        "--export", help="path or URL of the export (default: latest export)"
    )
    command.set_defaults(func=cmd_mastr)

    command = commands.add_parser("fetch", help="download the listed price sheets")
    command.set_defaults(func=cmd_fetch)

    command = commands.add_parser(
        "import", help="add a price sheet downloaded by hand (for manual DSOs)"
    )
    command.add_argument("url", help="URL of the sheet in sources/price_sheets.yml")
    command.add_argument("file", type=Path, help="the downloaded PDF")
    command.set_defaults(func=cmd_import)

    command = commands.add_parser(
        "build", help="read the fees of the downloaded price sheets (offline)"
    )
    command.set_defaults(func=cmd_build)

    command = commands.add_parser(
        "zenodo", help="upload the data files as a new version of the Zenodo record"
    )
    command.add_argument("version", help="version of the dataset, e.g. 0.1.0")
    command.add_argument(
        "--concept",
        help="concept record id of the record; without it, a new record is created",
    )
    command.add_argument("--date", help="publication date (default: today)")
    command.add_argument("--community", help="request this Zenodo community")
    command.add_argument(
        "--sandbox", action="store_true", help="use sandbox.zenodo.org"
    )
    command.add_argument(
        "--publish", action="store_true", help="publish (default: leave a draft)"
    )
    command.set_defaults(func=cmd_zenodo)

    command = commands.add_parser("check", help="validate sources/price_sheets.yml")
    command.set_defaults(func=cmd_check)

    command = commands.add_parser(
        "ranking", help="list the DSOs with the most postcodes and their state"
    )
    command.add_argument("--year", type=int, default=datetime.now(UTC).year)
    command.add_argument("--top", type=int, default=20)
    command.set_defaults(func=cmd_ranking)
    return main_parser


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    try:
        args.func(Paths(args.root), args)
    except SourceError as error:
        log.error("invalid sources/price_sheets.yml:\n%s", error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
