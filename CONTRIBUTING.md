<!--
SPDX-FileCopyrightText: Open Grid Fees Contributors

SPDX-License-Identifier: CC-BY-4.0
-->

# Contributing

Thanks for helping to collect the grid fees of all German DSOs! There are three kinds of
contributions, from easy to involved.

## 1. Add or update a price sheet (no code)

1. Pick a DSO: `open-grid-fees ranking --top 100` lists the DSOs with the most postcodes
   and the state of their sheet. "no sheet listed" is where help is needed most.
2. Find its MaStR number (`SNB...`) and name in `data/operators.csv`. The `website` column
   is a good start to find the sheet, usually under "Netzentgelte", "Netznutzung",
   "Preisblätter" or "Veröffentlichungspflichten".
3. Add the DSO to `sources/price_sheets.yml`, sorted by name:

   ```yaml
   - mastr_number: SNB916123648602
     name: Netze Duisburg GmbH
     price_sheets:
       2026: https://www.netze-duisburg.de/.../Preisblatt_Strom_2026_Final.pdf
   ```

   Use the sheet with the fees for electricity, not gas, and the URL of the PDF itself.
   If a DSO publishes final fees after preliminary ones, replace the URL of that year.
   Sheets of past years are welcome too. Prefer URLs that contain the year: a URL of
   the "current" sheet serves another sheet next year, which `build` may not notice.
   If a DSO publishes a file per voltage level, list the files of the year:

   ```yaml
       2026:
         - https://www.example.de/.../Preise-Mittelspannung-2026.pdf
         - https://www.example.de/.../Preise-Niederspannung-2026.pdf
   ```

   Their fees are merged. If two files disagree on a voltage level, it is dropped.
4. Check it:

   ```bash
   open-grid-fees check
   open-grid-fees fetch
   open-grid-fees build
   ```

   `data/price_sheets.csv` shows for your sheet the RLM voltage levels read (`rlm_levels`)
   and whether the SLP prices were read (`slp`).
   Compare one or two values in `data/grid_fees.csv` with the sheet.
5. Open a pull request. If levels or the SLP prices are missing, add the sheet anyway and
   say so in the pull request: it shows a layout the parsers do not know yet.

No time for a pull request? Open an issue with the template "Add or update a price sheet".

### DSOs that block automated downloads

Some DSOs answer automated downloads with a bot challenge (e.g. Cloudflare). This
project does not circumvent it. Their sheets are downloaded in a browser and imported:

1. Mark the DSO with `manual: true` in `sources/price_sheets.yml` and list the URL of
   each sheet as usual; `fetch` then never downloads it.
2. Import each downloaded file under its URL:

   ```bash
   open-grid-fees import https://www.example.de/.../Preisblatt-2026.pdf ~/Downloads/Preisblatt-2026.pdf
   open-grid-fees build
   ```

   `import` stores the file in `cache/` and its SHA-256 in `data/price_sheets.csv`.
   The fees stay in the dataset when others build it without the file, as for any
   sheet whose file is missing from the cache. Do not commit the PDFs.
3. Open a pull request with the changed `sources/price_sheets.yml` and `data/`.

## 2. Teach the parsers a new layout

The parsers are in `open_grid_fees/parsers/`, one module per customer group with one
function per table layout. See [docs/parsers.md](docs/parsers.md).

1. Add an excerpt of the sheet, as extracted by `open_grid_fees.extract.pdf_text`, to
   `tests/sheets.py` and a case to `test_parse_rlm_prices` in `tests/test_parsers.py` or
   `test_parse_slp_prices` in `tests/test_slp.py`.
2. Extend a parser or add one to `PARSERS`. Keep the rule: a value that fails the checks is
   dropped, never guessed.
3. Run `pytest`: the excerpts of all known layouts must still be read.

## 3. Read more fees

Monthly power prices, SLP special tariffs, metering or gas need a new module in
`open_grid_fees/parsers/` and new values of `customer_group` and `component` in
`data/grid_fees.csv`. Please open an issue first to agree on the columns.

## Development

```bash
python -m pip install -e ".[dev]"
pre-commit install   # ruff, ruff format, REUSE and YAML checks before each commit
pytest
```

Every file needs licence information ([REUSE](https://reuse.software)): code is
AGPL-3.0-or-later, data and documentation CC-BY-4.0 (see `REUSE.toml`).

By contributing you agree that your contribution is published under these licences.

## Releases (maintainers)

A release archives the data files on Zenodo as a new version of one record (the code is
not uploaded; it is linked by its tag):

1. Set `version` and `date-released` in `CITATION.cff` and the date in `CHANGELOG.md`.
2. Create a GitHub release with the tag `vX.Y.Z`. The workflow "Release dataset" uploads
   `data/`, `docs/data.md`, `CITATION.cff` and the licences and publishes the version.
3. After the first release, store the concept record id that the workflow prints as the
   repository variable `ZENODO_CONCEPT_ID`; later releases become new versions of it.

Secrets and variables: `ZENODO_TOKEN` (scopes `deposit:write`, `deposit:actions`), and
optionally `ZENODO_COMMUNITY`. To try a release, start the workflow by hand: it uses
sandbox.zenodo.org (`ZENODO_SANDBOX_TOKEN`, `ZENODO_SANDBOX_CONCEPT_ID`) and leaves a
draft unless "publish" is set. Locally: `ZENODO_TOKEN=... open-grid-fees zenodo 0.1.0
--sandbox`.
