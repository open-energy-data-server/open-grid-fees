# Parsers

`open_grid_fees.extract.pdf_text` extracts the text of a sheet with the column layout of its
tables (pdfplumber). The parsers in `open_grid_fees/parsers/` read the fees from this text.
Each module reads one customer group, with one function per table layout.

## RLM (`parsers/rlm.py`)

For each voltage level a sheet states four prices: the power price (EUR/kW/a) and the energy
price (ct/kWh) below and from an annual utilisation time of 2,500 h. Known layouts:

| parser | layout | example |
|---|---|---|
| `parse_article_ids` | one row per price with its article number `1-01-<level>-00<1..4>` | Stromnetz Berlin |
| `parse_rows` | one row per voltage level with the four prices; also net and gross prices in turn, or daily power prices | Netze BW, Netze Duisburg |
| `parse_bands` | one table per band of utilisation time with power and energy price | TEN Thüringer Energienetze |
| `parse_transposed` | a block per voltage level with a row for the energy and one for the power price | Netz Leipzig |

Row labels name the voltage level in many ways ("Umspannung zur Mittelspannung",
"Umspannung (MN)", "Mittelspannung einschl. Umspannung", "USp. HS/MS").
`parsers/common.py` maps them to the levels 1 to 7, also when a label is wrapped around the
row of prices or text stands beside the table.

In some sheets the label of a row stands in the line above its prices, in others in the
line below (e.g. RheinNetz). A row between two labels of different levels then belongs to
either. `label_sides` decides per table: a row with a label on one side only, such as the
first or last row, shows where the labels are. If the table does not show it, such rows
are dropped. Running text that crosses the columns of the prices is never taken as a
label.

## Checks of the RLM prices

Anlage 4 StromNEV requires both price pairs of a voltage level to cost the same at 2,500 h:

```
power_price_below + energy_price_below * 25 = power_price_from + energy_price_from * 25
```

A reading is used only if this holds within rounding (0.5 EUR/kW or 0.5 %, whichever is larger), the power price
rises and the energy price falls from 2,500 h. A voltage level is dropped if the parsers
disagree on it, and levels with the same prices are dropped, as one of them is labelled
wrongly. These rules make a parser fail safe: an unknown layout gives missing levels, not
wrong ones.

## SLP (`parsers/slp.py`)

Consumers without load profile metering (households, small businesses) pay an annual base
price (EUR/a) and an energy price (ct/kWh). Known layouts:

| parser | layout | example |
|---|---|---|
| `parse_article_ids` | one row per price with its article number `1-02-0-001` (base) and `1-02-0-002` (energy); prices per day and in EUR/kWh are converted | Stromnetz Berlin, EWE NETZ |
| `parse_columns` | a header naming both prices, in either order, and a row with the prices below it, net only or net and gross | Regionetz, Netze ODR |
| `parse_rows` | a row for the base price followed by a row for the energy price | Netz Leipzig |

The two prices cannot be checked against each other. A reading is used only if

- the base price lies between 10 and 500 EUR/a and the energy price between 1 and
  25 ct/kWh, far around all known prices;
- the gross prices, where the sheet states them, are the net prices plus 19 % VAT;
- the row is not a special tariff (storage heaters, heat pumps, charging points, street
  lighting, § 14a EnWG modules, low and high tariffs). In a table, the first other row is
  taken;
- all parsers that find prices in a sheet agree on them.

## § 14a EnWG modules (`parsers/controllable.py`)

Controllable consumption devices (heat pumps, wallboxes, storage, air conditioning) in the
low voltage grid pay reduced fees if the DSO may control them (BNetzA BK6-22-300 and
BK8-22/010-A):

- Modul 1: a flat discount per year on the grid fee;
- Modul 2: a reduced energy price for a device with its own meter.

Both follow from the SLP energy price by a formula of the BNetzA, which checks the
reading:

```
module_1_discount     = 80 EUR / 1.19 + 20 % * 3,750 kWh * energy_price
module_2_energy_price = 40 % * energy_price
```

The parser looks for a number matching the formula, within 0.04 EUR/a or 0.01 ct/kWh,
in the 15 lines after a mention of the module: "Modul 1", "pauschale
Netzentgeltreduzierung", "prozentuale Arbeitspreisreduzierung" or the article numbers
`1-02-0-015` and `1-02-0-016`. The mention of another module ends the search. Discounts
per day and prices in EUR/kWh are converted. The modules are read only from 2024, and
only if the SLP prices of the sheet were read.

A DSO whose fees deviate from the formula, e.g. as it computed with another energy price,
gets no value for the module.

### Modul 3 (`parsers/time_variable.py`)

Since April 2025, a device with a smart meter may combine Modul 1 with Modul 3: three
energy prices by time of day. The BNetzA bounds them (BDEW Anwendungshilfe Modul 3):

| tariff | price |
|---|---|
| standard (ST) | the SLP energy price |
| high (HT) | above the ST, at most twice the ST |
| low (NT) | 10 to 40 % of the ST |

Two parsers look for the HT and the NT within 40 lines after a mention of Modul 3:

| parser | layout | example |
|---|---|---|
| `parse_labels` | a line naming the tariff ("Hochlasttarifstufe", "HT", "Niedrigtarif", article numbers `1-02-0-017` and `1-02-0-018`) with its price, or a line of tariff prices within two lines around it | Regionetz, Stromnetz Berlin |
| `parse_rows` | a row of tariff prices below a header naming the HT and the NT | MITNETZ Strom, Bonn-Netz |

A line of tariff prices holds the ST, or only prices within the bounds of the
tariffs and their gross prices, so that a row of another table, e.g. RLM prices, is
not read. Gross prices are ignored. A reading needs the HT and the NT, each with one
price: many DSOs set the NT to 40 % of the ST, which is the energy price of Modul 2
as well, so an NT alone may be the price of Modul 2.

### Time windows of Modul 3 (`parsers/time_windows.py`)

The windows are read from sheets whose prices of Modul 3 were read, near a mention of
Modul 3. Only lines with whole quarter hours count, e.g. `17:30 - 19:30`, `17 Uhr bis
22 Uhr`; a window cut at the end of a line, e.g. `von 23 Uhr bis`, gives no windows.

| layout | example |
|---|---|
| a line naming one tariff with its windows | `Hochtarif 8,48 16:45 – 19:45` (Bielefelder Netz) |
| a column per quarter, a dash where Modul 3 does not apply | `Zeiten Hochlasttarif (HT) 17:30 - 19:30  -  -  17:30 - 19:30` (AllgäuNetz) |
| cells of several lines: the windows of a tariff above and below its label | Stadtwerke Mühlacker, eneREGIO, WEMAG Netz |

In a table of cells, a line of windows without a label belongs to the label above or
below it. The labels of a table stand all at the top of their cells, all at the bottom
or all in the middle, half a line off at most, counting blank lines. Each way to split
the lines that fits one of these and covers the day once with the three tariffs is
tried; if they give different windows, the sheet gives none.

The quarters are read from the columns, or from a statement such as `Q1 + Q4`,
`Q1 bis Q4`, `im 1., 2. und 4. Quartal`, `im ersten und vierten Quartal` or a row of
`Ja` and `Nein` below the four quarters. General rules such as "in mindestens zwei
Quartalen" are skipped. A sheet stating two different sets of quarters gives no
windows.

## Adding a layout

1. Extract the text: `python -c "from pathlib import Path; from open_grid_fees.extract import pdf_text; print(pdf_text(Path('sheet.pdf').read_bytes()))"`
2. Add a short excerpt of the table to `tests/sheets.py` and the expected values to the
   test of the parser: `tests/test_parsers.py` (RLM), `test_slp.py`,
   `test_controllable.py`, `test_time_variable.py` or `test_time_windows.py`.
3. Extend the parser that is closest to the layout, or add a function to `PARSERS`.
4. `pytest` must read all excerpts.
