<!--
SPDX-FileCopyrightText: Open Grid Fees Contributors

SPDX-License-Identifier: CC-BY-4.0
-->

# Open Grid Fees

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25200694.svg)](https://doi.org/10.5281/zenodo.25200694)
[![CI](https://github.com/open-energy-data-server/open-grid-fees/actions/workflows/ci.yml/badge.svg)](https://github.com/open-energy-data-server/open-grid-fees/actions/workflows/ci.yml)
[![REUSE](https://img.shields.io/badge/REUSE-compliant-green)](https://reuse.software)
[![Data: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-blue)](LICENSES/CC-BY-4.0.txt)
[![Code: AGPL-3.0](https://img.shields.io/badge/code-AGPL--3.0--or--later-blue)](LICENSES/AGPL-3.0-or-later.txt)

Grid fees (Netzentgelte) of German electricity distribution system operators (DSOs),
read from the price sheets they publish, and the DSOs of each postcode from the
Marktstammdatenregister (MaStR).

The more than 800 DSOs must publish their fees "in einem Format, das eine automatisierte
Auslesung der veröffentlichten Daten ermöglicht" (§ 21 (4) EnWG), but there is no open
collection of them. This is one.

## Data

The files are in [`data/`](data/), described column by column in
[docs/data.md](docs/data.md). Each release is archived on
[Zenodo](https://doi.org/10.5281/zenodo.25200694).

| file | content | licence |
|---|---|---|
| `grid_fees.csv` | one row per price: DSO, year, customer group, voltage level, component, value | CC BY 4.0 |
| `time_windows.csv` | high and low tariff windows of § 14a Modul 3, per quarter | CC BY 4.0 |
| `price_sheets.csv` | every price sheet read, with URL and SHA-256 | CC BY 4.0 |
| `coverage.csv` | share of postcodes covered, per year and customer group | CC BY 4.0, DL-DE-BY-2.0 |
| `operators.csv` | the DSOs in the MaStR and the number of their postcodes | DL-DE-BY-2.0 |
| `postcode_operators.csv` | the DSOs of each postcode | DL-DE-BY-2.0 |
| `metadata.json` | [OEMetadata](https://github.com/OpenEnergyPlatform/oemetadata) 2.0 of all files | CC0 1.0 |

What is read, as net prices:

- **RLM** (load profile metering): power price (EUR/kW/a) and energy price (ct/kWh) per
  voltage level, below and from 2,500 full load hours.
- **SLP** (standard load profile, e.g. households): base price (EUR/a) and energy price
  (ct/kWh).
- **§ 14a EnWG** (controllable devices such as heat pumps and wallboxes): the discount
  of Modul 1, the energy price of Modul 2 (from 2024), the high and low prices of
  Modul 3 and their time windows (from 2025).

Fees of the main DSO of each postcode:

```python
import pandas as pd

fees = pd.read_csv("data/grid_fees.csv")
postcodes = pd.read_csv("data/postcode_operators.csv", dtype={"zip_code": str})
households = fees[(fees.year == 2026) & (fees.customer_group == "slp")]
by_postcode = postcodes[postcodes.main_operator == 1].merge(
    households, on="operator_mastr_number"
)
```

## Coverage

Share of postcodes whose DSO's fees are in the data (103 DSOs, years from 2009):

| year | SLP | RLM | § 14a |
|---|---:|---:|---:|
| 2023 | 41 % | 43 % | |
| 2024 | 57 % | 59 % | 56 % |
| 2025 | 64 % | 65 % | 63 % |
| 2026 | 76 % | 79 % | 74 % |
| 2027 | 67 % | 70 % | 66 % |

`open-grid-fees ranking` lists the DSOs by number of postcodes and the state of their
sheets: the missing ones at the top are where contributions help most.

The seven E.ON DSOs block automated downloads (Cloudflare). This project does not
circumvent that: their sheets are downloaded in a browser and imported by hand, so they
are updated less often.

## How it works

```mermaid
flowchart LR
    subgraph inputs["Inputs"]
        direction TB
        bnetza["BNetzA<br/>MaStR export (XML)"]
        dso["DSO websites<br/>price sheets (PDF)"]
        yml["sources/price_sheets.yml<br/>URL per DSO and year<br/><i>maintained by hand</i>"]
    end

    mastr(["mastr"])
    fetch(["fetch"])
    build(["build<br/>parse and check"])
    cache[("cache/#lt;sha256#gt;.pdf<br/><i>not in git</i>")]

    subgraph data["data/ (in git)"]
        direction TB
        operators["operators.csv"]
        postcodes["postcode_operators.csv"]
        sheets["price_sheets.csv"]
        fees["grid_fees.csv"]
        windows["time_windows.csv"]
        coverage["coverage.csv"]
        meta["metadata.json"]
    end

    bnetza --> mastr --> operators & postcodes
    dso & yml --> fetch --> cache --> build
    fetch --> sheets
    build --> fees & windows & coverage & meta
    postcodes -. postcodes per DSO .-> build
```

- `sources/price_sheets.yml` lists the URL of each DSO's sheet per year. It is the only
  file edited by hand.
- `fetch` downloads the sheets. Past years are final; the current and next year are
  downloaded again on every run, as preliminary fees (due by 15 October) are replaced
  by final ones in December or January.
- `build` reads the fees offline: the same files give the same data.
- `mastr` assigns postcodes to DSOs by the grid connection points of the solar units.

The sheets have no common layout. Several parsers try the known layouts, and every value
must pass a check:

```mermaid
flowchart LR
    pdf["price sheet<br/>(PDF)"] --> year{"names<br/>its year?"}
    year -- no --> skip["not read"]
    year -- yes --> rlm["RLM parsers"] --> anlage4{"Anlage 4 StromNEV:<br/>both price pairs cost<br/>the same at 2,500 h?"}
    year -- yes --> slp["SLP parsers"] --> plausible{"plausible,<br/>gross = net + 19 % VAT,<br/>parsers agree?"}
    plausible -- yes --> module["§ 14a parser"] --> formula{"matches the<br/>formula or bounds<br/>of the BNetzA?"}
    anlage4 -- yes --> fees[("grid_fees.csv")]
    plausible -- yes --> fees
    formula -- yes --> fees
```

A value that fails is left out, so an unknown layout leaves a gap rather than a wrong
value. Details in [docs/parsers.md](docs/parsers.md).

A GitHub workflow runs `fetch` and `build` weekly from October to January and monthly
otherwise, and `mastr` monthly. Every change of the data goes through a pull request.

## Usage

```bash
python -m pip install -e .
open-grid-fees mastr            # DSOs and postcodes from the latest MaStR export (~3 GB)
open-grid-fees fetch            # download the listed price sheets
open-grid-fees import URL FILE  # add a sheet downloaded by hand
open-grid-fees build            # read the fees
open-grid-fees ranking          # DSOs by postcodes, with the state of their sheets
open-grid-fees check            # validate sources/price_sheets.yml
```

## Limitations

- Preliminary and final fees are not told apart: the sheets do not state it reliably.
- Not read: monthly power prices, special SLP tariffs, metering, surcharges, gas.
- Modul 3 time windows are read from fewer sheets than its prices and checked less
  strictly ([docs/data.md](docs/data.md#time_windowscsv)).
- Postcodes are assigned by solar units: a postcode without any is missing, and one
  served by several DSOs goes to the DSO with the most units.

## Contributing

Adding a price sheet takes one entry in `sources/price_sheets.yml` and no code. See
[CONTRIBUTING.md](CONTRIBUTING.md).

## Licence and citation

- Data: [CC BY 4.0](LICENSES/CC-BY-4.0.txt), Open Grid Fees Contributors.
- `operators.csv`, `postcode_operators.csv` and the postcode counts in `coverage.csv`:
  modified from data of the Bundesnetzagentur, Marktstammdatenregister
  ([Datendownload](https://www.marktstammdatenregister.de/MaStR/Datendownload)),
  [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0).
- Code: [AGPL-3.0-or-later](LICENSES/AGPL-3.0-or-later.txt).

The price sheets of the DSOs are binding; every value names the SHA-256 of its sheet.
Please cite the Zenodo version you used; [10.5281/zenodo.25200694](https://doi.org/10.5281/zenodo.25200694)
resolves to the latest. See also [CITATION.cff](CITATION.cff).
