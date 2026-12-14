<!--
SPDX-FileCopyrightText: Open Grid Fees Contributors

SPDX-License-Identifier: CC-BY-4.0
-->

# Open Grid Fees

[![CI](https://github.com/open-energy-data-server/open-grid-fees/actions/workflows/ci.yml/badge.svg)](https://github.com/open-energy-data-server/open-grid-fees/actions/workflows/ci.yml)
[![REUSE](https://img.shields.io/badge/REUSE-compliant-green)](https://reuse.software)
[![Data: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-blue)](LICENSES/CC-BY-4.0.txt)
[![Code: AGPL-3.0](https://img.shields.io/badge/code-AGPL--3.0--or--later-blue)](LICENSES/AGPL-3.0-or-later.txt)

An open dataset of the grid fees (Netzentgelte) of German electricity distribution system
operators (DSOs), read from the price sheets the DSOs publish, and of the DSOs of each
postcode, derived from the Marktstammdatenregister (MaStR).

Grid fees are a large part of the electricity price, and they differ by DSO. Each of the
more than 800 German electricity DSOs must publish its fees, "in einem Format, das eine automatisierte
Auslesung der veröffentlichten Daten ermöglicht" (§ 21 (4) EnWG), but there is no central,
open collection. This project builds one, starting with the DSOs that serve the most
postcodes, and grows with contributions.

## The dataset

All files are in [`data/`](data/), as CSV (UTF-8, comma-separated). See
[docs/data.md](docs/data.md) for every column. `main` holds the latest reviewed state;
each release is also archived on Zenodo with a DOI (data files only), which is the
version to cite and to use in models.

| file | content | licence |
|---|---|---|
| `grid_fees.csv` | one row per price: DSO, year, carrier, customer group, voltage level, component, unit, value | CC BY 4.0 |
| `time_windows.csv` | the daily windows of the high and low tariff of Modul 3 of § 14a EnWG, per quarter | CC BY 4.0 |
| `price_sheets.csv` | each listed price sheet with URL, SHA-256 and which fees were read | CC BY 4.0 |
| `coverage.csv` | share of the postcodes whose main DSO has fees, per year and customer group | CC BY 4.0 and DL-DE-BY-2.0 |
| `operators.csv` | every electricity DSO in the MaStR with its postcodes | DL-DE-BY-2.0 |
| `postcode_operators.csv` | the DSOs of each postcode and their share | DL-DE-BY-2.0 |
| `metadata.json` | metadata of all files in the [OEMetadata](https://github.com/OpenEnergyPlatform/oemetadata) standard 2.0, linked to the Open Energy Ontology | CC0 1.0 |

Currently read:

- consumers with load profile metering (RLM): power price (EUR/kW/a) and energy price
  (ct/kWh) per voltage level, below and from an annual utilisation time of 2,500 h;
- consumers with a standard load profile (SLP), e.g. households: base price (EUR/a) and
  energy price (ct/kWh) of the standard tariff;
- controllable consumption devices under § 14a EnWG, e.g. heat pumps and wallboxes: the
  discount of Modul 1 (EUR/a) and the energy price of Modul 2 (ct/kWh), from 2024, and
  the high and low energy prices of Modul 3 (ct/kWh) and their time windows, from 2025.

All prices are net. The years reach back to 2009, as far as the DSOs still publish their
past sheets; `coverage.csv` shows the coverage of each year.

Grid fees of the main DSO of each postcode, e.g. with pandas:

```python
import pandas as pd

fees = pd.read_csv("data/grid_fees.csv", dtype={"year": int})
postcodes = pd.read_csv("data/postcode_operators.csv", dtype={"zip_code": str})
main = postcodes[postcodes["main_operator"] == 1]
medium_voltage = fees[(fees["year"] == 2026) & (fees["voltage_level_name"] == "MS")]
by_postcode = main.merge(medium_voltage, on="operator_mastr_number")
```

## Coverage

The DSOs with the most postcodes come first. `open-grid-fees ranking` shows their state;
the list of the missing ones is where contributions help most.

The 20 DSOs that are the main DSO of the most postcodes (MaStR export of 9 December
2026), with the state of their 2026 sheet from `open-grid-fees ranking --top 20`
and the reason where none is read:

| # | DSO | postcodes | share | cumulative | 2026 sheet |
|---:|---|---:|---:|---:|---|
| 1 | Bayernwerk Netz GmbH | 1025 | 12.6 % | 12.6 % | RLM: 6 voltage levels, SLP, § 14a |
| 2 | Netze BW GmbH | 570 | 7.0 % | 19.5 % | RLM: 5 voltage levels, SLP, § 14a |
| 3 | Westnetz GmbH | 502 | 6.2 % | 25.7 % | RLM: 6 voltage levels, SLP, § 14a |
| 4 | Schleswig-Holstein Netz GmbH | 310 | 3.8 % | 29.5 % | RLM: 6 voltage levels, SLP, § 14a |
| 5 | Mitteldeutsche Netzgesellschaft Strom mbH | 304 | 3.7 % | 33.2 % | RLM: 5 voltage levels, SLP, § 14a |
| 6 | E.DIS Netz GmbH | 241 | 3.0 % | 36.2 % | RLM: 5 voltage levels, SLP, § 14a |
| 7 | LEW Verteilnetz GmbH | 238 | 2.9 % | 39.1 % | tables are images (2026 only) |
| 8 | Avacon Netz GmbH | 215 | 2.6 % | 41.7 % | RLM: 6 voltage levels, SLP, § 14a |
| 9 | EWE NETZ GmbH | 211 | 2.6 % | 44.3 % | RLM: 4 voltage levels, SLP, § 14a |
| 10 | N-ERGIE Netz GmbH | 209 | 2.6 % | 46.9 % | RLM: 5 voltage levels, SLP, § 14a |
| 11 | Stromnetz Berlin GmbH | 190 | 2.3 % | 49.2 % | RLM: 5 voltage levels, SLP, § 14a |
| 12 | EAM Netz GmbH | 177 | 2.2 % | 51.4 % | RLM: 4 voltage levels, SLP, § 14a |
| 13 | Syna GmbH | 174 | 2.1 % | 53.5 % | RLM: 4 voltage levels, SLP, § 14a |
| 14 | Pfalzwerke Netz AG | 156 | 1.9 % | 55.4 % | RLM: 5 voltage levels, SLP, § 14a |
| 15 | TEN Thüringer Energienetze GmbH & Co. KG | 135 | 1.7 % | 57.1 % | RLM: 5 voltage levels, SLP, § 14a |
| 16 | Hamburger Energienetze GmbH | 98 | 1.2 % | 58.3 % | RLM: 6 voltage levels |
| 17 | Netze ODR GmbH | 91 | 1.1 % | 59.4 % | RLM: 4 voltage levels, SLP, § 14a |
| 18 | Westfalen Weser Netz GmbH | 90 | 1.1 % | 60.5 % | RLM: 5 voltage levels, SLP, § 14a |
| 19 | RheinNetz GmbH | 86 | 1.1 % | 61.5 % | RLM: 5 voltage levels, SLP, § 14a |
| 20 | naturenergie netze GmbH | 83 | 1.0 % | 62.5 % | RLM: 5 voltage levels, SLP, § 14a |

Seven of the 20 largest DSOs, all of them in the E.ON group, block automated downloads
with a Cloudflare challenge. This project does not circumvent such blocks: their sheets
are downloaded in a browser and imported with `open-grid-fees import` (see
[CONTRIBUTING.md](CONTRIBUTING.md#dsos-that-block-automated-downloads)), so they are
updated less often. As § 21 (4) EnWG requires the fees to be published in a format that
"eine automatisierte Auslesung ermöglicht", we ask these DSOs to allow it.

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

1. `sources/price_sheets.yml` lists the URL of the price sheet of each DSO and year. This
   is the only file maintained by hand.
2. `fetch` downloads the sheets, named by their SHA-256. Sheets of the current and later
   years are downloaded again on every run, as DSOs publish preliminary fees until
   15 October (§ 20 (1) EnWG) and final fees in December or January.
3. `build` reads the fees, offline and deterministic: the same files give the same data
   with the same version of pdfplumber and pdfminer.six.
4. `mastr` derives the DSOs and their postcodes from the MaStR: the DSO of the grid
   connection point of each solar unit, counted per postcode.

The sheets have no common layout, so several parsers try the known layouts, and each
value must pass a check before it enters the data:

```mermaid
flowchart LR
    pdf["price sheet<br/>(PDF)"] --> year{"names<br/>its year?"}
    year -- no --> skip["not read,<br/>read_error says why"]
    year -- yes --> rlm["RLM parsers"] --> anlage4{"Anlage 4 StromNEV:<br/>both price pairs cost<br/>the same at 2,500 h?"}
    year -- yes --> slp["SLP parsers"] --> plausible{"plausible,<br/>gross = net + 19 % VAT,<br/>parsers agree?"}
    plausible -- yes --> module["§ 14a parser"] --> formula{"matches the<br/>formula or bounds<br/>of the BNetzA?"}
    anlage4 -- yes --> fees[("grid_fees.csv")]
    plausible -- yes --> fees
    formula -- yes --> fees
```

A value that fails its check is left out: an unknown layout leads to a gap, not to a
wrong value. A sheet that does not name its year, or is valid from 1 January of the next
year, is not read, as its URL may serve the sheet of another year. See
[docs/parsers.md](docs/parsers.md).

A GitHub workflow runs `fetch` and `build` monthly, weekly from October to January when
the DSOs publish the fees of the next year, and whenever `sources/price_sheets.yml`
changes. `mastr` runs monthly. The workflow opens a pull request with the changed data.

## Usage

```bash
python -m pip install -e .
open-grid-fees mastr      # DSOs and postcodes from the latest MaStR export (~3 GB download)
open-grid-fees fetch      # download the listed price sheets
open-grid-fees build      # read the fees
open-grid-fees ranking    # DSOs with the most postcodes and the state of their sheets
open-grid-fees check      # validate sources/price_sheets.yml
```

## Contributing

Most help is needed in adding price sheets: one entry in `sources/price_sheets.yml`, no
code. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Limitations

- Only DSOs listed in `sources/price_sheets.yml` are covered.
- Some DSOs block automated downloads with a Cloudflare challenge. Their sheets are
  imported by hand (`manual: true` in the list) and follow new sheets only when someone
  imports them.
- Whether a sheet holds preliminary or final fees is not recorded: the text of a sheet
  does not tell it reliably. Sheets of the next year are preliminary until the DSO
  publishes the final ones, usually in December, and `fetch` then replaces them if the
  URL stays the same.
- Not read yet: monthly power prices, SLP special tariffs, metering, gas.
- The time windows of Modul 3 are read from fewer sheets than its prices, only from
  clear layouts, and are checked less strictly, see
  [docs/data.md](docs/data.md#time_windowscsv).
- The DSOs of a postcode are counted from its solar units: postcodes without solar units
  are missing, and a postcode served by several DSOs is assigned to the one with the most
  units (`main_operator`). `share` gives the split.

## Licences and citation

- Code: [AGPL-3.0-or-later](LICENSES/AGPL-3.0-or-later.txt)
- Dataset: [CC BY 4.0](LICENSES/CC-BY-4.0.txt), "Open Grid Fees Contributors"
- `operators.csv`, `postcode_operators.csv`, and the postcode counts in `coverage.csv`:
  derived from data of the Bundesnetzagentur, Marktstammdatenregister
  ([Datendownload](https://www.marktstammdatenregister.de/MaStR/Datendownload)),
  [Datenlizenz Deutschland – Namensnennung – Version 2.0](https://www.govdata.de/dl-de/by-2-0)
  ([text](LICENSES/DL-DE-BY-2.0.txt)). Modified: only selected fields, aggregated per DSO
  and postcode.

The grid fees are published by the DSOs. This project only collects them; the price sheet
of the DSO is binding. Each row names the SHA-256 of its sheet, and `price_sheets.csv` its
URL. The project complies with [REUSE](https://reuse.software). To cite it, use the DOI
of the Zenodo version you used, or see [CITATION.cff](CITATION.cff).
