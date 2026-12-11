# Data

All files are CSV, UTF-8, comma-separated, with a header. Missing values are empty.

## grid_fees.csv

One row per price. Sorted by DSO, year, customer group and voltage level.

| column | content |
|---|---|
| `operator_mastr_number` | MaStR number of the DSO (`SNB...`) |
| `operator_name` | name of the DSO |
| `year` | year the fees apply to |
| `carrier` | `electricity`; reserved for gas grid fees later |
| `customer_group` | `rlm`: consumers with load profile metering; `slp`: consumers without, with a standard load profile (households, small businesses); `controllable`: controllable consumption devices under § 14a EnWG (heat pumps, wallboxes) |
| `voltage_level` | 1 = HöS, 2 = HöS/HS, 3 = HS, 4 = HS/MS, 5 = MS, 6 = MS/NS, 7 = NS; empty for `slp` and `controllable` |
| `voltage_level_name` | short name of the voltage level, e.g. `MS/NS` |
| `component` | `power_price`, `energy_price`, `base_price` (`slp`), `module_1_discount`, `module_2_energy_price`, `module_3_energy_price_high` or `module_3_energy_price_low` (`controllable`) |
| `utilisation` | annual utilisation time: `below_2500h` or `from_2500h`; empty for `slp` and `controllable` |
| `unit` | `EUR/kW/a` (power price), `ct/kWh` (energy price) or `EUR/a` (base price) |
| `value` | net price |
| `source_sha256` | SHA-256 of the price sheet, see `price_sheets.csv` |

The annual grid fee of an RLM consumer is

```
power_price * peak load [kW] + energy_price / 100 * energy [kWh]
```

with the prices of its utilisation time (energy / peak load). Sheets with daily power prices
(EUR/kW/d) are converted to annual ones (* 365, rounded to cents).

The annual grid fee of an SLP consumer is

```
base_price + energy_price / 100 * energy [kWh]
```

These are the prices of the standard SLP tariff, which nearly all SLP consumers connected to
the low voltage grid pay. Special tariffs (storage heaters, heat pumps, § 14a EnWG modules,
low and high tariffs) are not included. Base prices per day are converted to annual ones in
sheets with article numbers; in other layouts they fail the plausibility bounds and are not
read.

Controllable consumption devices under § 14a EnWG connected since 2024 (heat pumps,
wallboxes, storage, air conditioning in the low voltage grid) choose a module:

- `module_1_discount` (EUR/a, a positive amount): Modul 1, the default, is subtracted
  from the annual grid fee of the SLP or RLM connection of the device, which cannot fall
  below zero;
- `module_2_energy_price` (ct/kWh): Modul 2, the energy price of a device with its own
  meter, instead of the SLP energy price; without a base price;
- `module_3_energy_price_high` and `module_3_energy_price_low` (ct/kWh): Modul 3, from
  2025, combined with Modul 1 and a smart meter: the energy prices of the high and the
  low tariff, which apply in the time windows of the DSO instead of the SLP energy
  price, the standard tariff.

Modul 1 and 2 are read only if they match the formula of the BNetzA, Modul 3 only
within the bounds of the BNetzA, see [parsers.md](parsers.md). The time windows of
Modul 3 are in `time_windows.csv`.

Not included: surcharges (KWKG, § 19 StromNEV, offshore), concession fees, metering, taxes.

## time_windows.csv

The daily time windows of the high and the low tariff of Modul 3 (§ 14a EnWG), one row
per window and quarter. The standard tariff applies at all other times, and in the
quarters without rows. The prices are in `grid_fees.csv`.

| column | content |
|---|---|
| `operator_mastr_number`, `operator_name`, `year`, `carrier` | as in `grid_fees.csv` |
| `quarter` | quarter of the year, 1 to 4 |
| `tariff` | `high` or `low` |
| `start` | start of the window, `HH:MM` local time |
| `end` | end of the window, `HH:MM`, excluded; `24:00` is midnight. A window ending before its start runs over midnight, e.g. `22:00` to `06:00` |
| `source_sha256` | SHA-256 of the price sheet, see `price_sheets.csv` |

The windows are checked less strictly than the prices: there is no control
calculation like that of Anlage 4 StromNEV. A sheet gives windows only if

- its prices of Modul 3 were read;
- the HT has at least 2 hours a day and the NT at least 15 minutes, and they do not
  overlap (BNetzA);
- the windows apply in at least two quarters, the same in each;
- the windows of the three tariffs cover each quarter hour of the day once, if the
  sheet gives those of the ST as well.

Unclear layouts give no windows rather than guessed ones, see
[parsers.md](parsers.md). The BNetzA asks the DSOs to set the windows so that a
household with the standard load profile pays the same as with the standard tariff.
This is not checked: the DSOs use different load profiles, and the sheets we read
deviate from this by a factor of up to 4.

## price_sheets.csv

One row per listed file in `sources/price_sheets.yml`: mostly one per DSO and year,
several if a DSO publishes a file per voltage level. The fees of the files of one year
are merged; a voltage level on which they disagree is dropped. `source_sha256` in
`grid_fees.csv` names the file each price comes from.

| column | content |
|---|---|
| `operator_mastr_number`, `operator_name`, `year`, `url` | as listed |
| `carrier` | `electricity` |
| `sha256` | SHA-256 of the downloaded file, empty if it was never downloaded |
| `fetched_at` | when this file (this `sha256`) was first downloaded or imported (UTC) |
| `fetch_error` | error of the last download; `sha256` then still names the last file if the URL is unchanged, and `build` keeps its fees. For DSOs that block automated downloads (`manual: true` in the list), sheets are imported by hand and never downloaded; `not imported yet` marks a listed sheet that was not imported |
| `rlm_levels` | number of RLM voltage levels read; `0`: none, e.g. the parsers do not know the layout |
| `slp` | `1`: the SLP prices were read, `0`: not |
| `modules_14a` | the § 14a EnWG modules read, e.g. `1+2+3`; empty: none |
| `read_error` | why nothing was read, if known: the file has no text (a scan), or the sheet does not name its year or is valid from 1 January of the next year, i.e. the URL serves the sheet of another year |

## coverage.csv

| column | content |
|---|---|
| `year` | year |
| `carrier` | `electricity`: the postcodes are assigned to electricity DSOs |
| `customer_group` | `rlm`, `slp` or `controllable` (from 2024) |
| `operators` | DSOs with fees of the customer group for the year |
| `zip_codes` | postcodes whose main DSO has fees |
| `zip_code_share` | share of all postcodes in `postcode_operators.csv` |

The postcodes are assigned to their DSO of today (latest MaStR export), also for past
years. Grid areas that changed hands are therefore counted for their current DSO.

## operators.csv

Every electricity DSO in the MaStR: every actor with a MaStR number `SNB...` and the role
"Anschlussnetzbetreiber" or a grid connection point. Sorted by `main_zip_codes`. The file
has more rows than there are DSOs in the statistics of the Bundesnetzagentur, as it also
holds e.g. closed distribution systems and DSOs without solar units; about 720 are the main
DSO of at least one postcode.

| column | content |
|---|---|
| `operator_mastr_number` | MaStR number |
| `name`, `website`, `postal_code`, `city` | from the MaStR |
| `bdew_code` | market partner ID (BDEW code) of the role "Anschlussnetzbetreiber" |
| `units` | solar units connected to the DSO |
| `zip_codes` | postcodes with at least one of these units |
| `main_zip_codes` | postcodes in which the DSO has the most units |
| `main_zip_code_share` | `main_zip_codes` / all postcodes |

## postcode_operators.csv

The DSOs of each postcode, counted from the grid connection points of its solar units.

| column | content |
|---|---|
| `zip_code` | postcode |
| `operator_mastr_number` | MaStR number of the DSO |
| `units` | solar units of the postcode connected to the DSO |
| `share` | `units` / all units of the postcode |
| `main_operator` | `1` for the DSO with the most units (the lower MaStR number on a tie) |

## metadata.json

The metadata of all files in the Open Energy Metadata standard
([OEMetadata](https://github.com/OpenEnergyPlatform/oemetadata) 2.0), used by the
[Open Energy Platform](https://openenergyplatform.org): title, description, licence,
sources and temporal and spatial coverage of each file, and the type, unit and meaning
of each column. Columns are linked to terms of the
[Open Energy Ontology](https://openenergyplatform.org/ontology/) where one exists, e.g.
`value` to "fee" (OEO_00020126) and `voltage_level` to the OEO voltage levels. `build`
writes the file, and a test checks it against the OEMetadata schema and the CSV
headers.

## Reading the MaStR

`open-grid-fees mastr` reads the export with `open_grid_fees/mastr.py`, which streams the
XML files and keeps only the few fields it needs. It does not use
[open-mastr](https://github.com/OpenEnergyPlatform/open-MaStR), which builds a complete,
cleansed database of the export: the right tool for working with the MaStR as a whole,
but a detour for counting solar units per postcode and DSO. On the export of
9 December 2026:

| | time | result |
|---|---|---|
| `mastr.py` | 7.5 min | the two CSV files |
| open-mastr 1.1.0, `data=["solar", "market", "grid"]`, default settings | stopped after 25 min at about 60 % | SQLite database of 5.4 GB so far |

The price: field names of the export are maintained here, e.g. `LokationMaStRNummer`, which
open-mastr normalises. `mastr` fails if no solar unit can be assigned to a DSO, so that a
renamed field does not go unnoticed.
