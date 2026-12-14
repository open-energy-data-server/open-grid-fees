<!--
SPDX-FileCopyrightText: Open Grid Fees Contributors

SPDX-License-Identifier: CC-BY-4.0
-->

# Contributing

## Add or update a price sheet

No code needed.

1. Pick a DSO: `open-grid-fees ranking --top 100` lists the DSOs by number of postcodes
   with the state of their sheets. Large DSOs without a sheet matter most.
2. Look up its MaStR number (`SNB...`) and website in `data/operators.csv`. Sheets are
   usually under "Netzentgelte", "Netznutzung" or "Veröffentlichungspflichten".
3. Add it to `sources/price_sheets.yml`, sorted by name, with the URL of the PDF:

   ```yaml
   - mastr_number: SNB916123648602
     name: Netze Duisburg GmbH
     price_sheets:
       2026: https://www.netze-duisburg.de/.../Preisblatt_Strom_2026_Final.pdf
   ```

   - Electricity, not gas. Past years are welcome.
   - When final fees replace preliminary ones, replace the URL of that year.
   - Prefer URLs that contain the year; a URL of the "current" sheet serves another
     year's sheet later.
   - Several files per year (e.g. one per voltage level) go in a list; a voltage level
     on which they disagree is dropped.

4. Check it:

   ```bash
   open-grid-fees check && open-grid-fees fetch && open-grid-fees build
   ```

   `rlm_levels`, `slp` and `modules_14a` in `data/price_sheets.csv` show what was read.
   Compare a value or two in `data/grid_fees.csv` with the sheet.
5. Open a pull request, also if not everything was read: it shows a layout the parsers
   do not know yet.

No time for a pull request? Use the issue template "Add or update a price sheet".

### DSOs that block automated downloads

This project does not circumvent bot challenges such as Cloudflare. For such DSOs, set
`manual: true` in `sources/price_sheets.yml`, so that `fetch` skips them, download the
sheets in a browser and import each under its listed URL:

```bash
open-grid-fees import https://www.example.de/.../Preisblatt-2026.pdf ~/Downloads/Preisblatt-2026.pdf
open-grid-fees build
```

Commit the changed `data/`, never the PDFs. The values stay in the dataset when others
build it without the file.

## Teach the parsers a new layout

See [docs/parsers.md](docs/parsers.md#adding-a-layout). Keep the rule: a value that
fails the checks is dropped, never guessed.

## Read more fees

Monthly power prices, special SLP tariffs, metering or gas need new values of
`customer_group` and `component`. Please open an issue first to agree on them.

## Development

```bash
python -m pip install -e ".[dev]"
pre-commit install   # ruff, REUSE and YAML checks
pytest
```

Every file needs licence information ([REUSE](https://reuse.software), see
`REUSE.toml`): code AGPL-3.0-or-later, data and documentation CC BY 4.0. By contributing
you agree to publish your contribution under these licences.

## Releases

A GitHub release `vX.Y.Z` publishes the data files as a new version of the Zenodo record
(workflow "Release dataset").

1. Set `version` and `date-released` in `CITATION.cff` and the date in `CHANGELOG.md`.
2. Create the release on GitHub.

Repository settings: secret `ZENODO_TOKEN` (scopes `deposit:write`, `deposit:actions`),
variable `ZENODO_CONCEPT_ID` (printed by the first release), optionally
`ZENODO_COMMUNITY`. Started by hand, the workflow uses sandbox.zenodo.org
(`ZENODO_SANDBOX_TOKEN`, `ZENODO_SANDBOX_CONCEPT_ID`) and leaves a draft unless
"publish" is set.
