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

## Checks

Anlage 4 StromNEV requires both price pairs of a voltage level to cost the same at 2,500 h:

```
power_price_below + energy_price_below * 25 = power_price_from + energy_price_from * 25
```

A reading is used only if this holds within rounding (0.5 EUR/kW or 0.5 %), the power price
rises and the energy price falls from 2,500 h. A voltage level is dropped if the parsers
disagree on it, and levels with the same prices are dropped, as one of them is labelled
wrongly. These rules make a parser fail safe: an unknown layout gives missing levels, not
wrong ones.

## Adding a layout

1. Extract the text: `python -c "from pathlib import Path; from open_grid_fees.extract import pdf_text; print(pdf_text(Path('sheet.pdf').read_bytes()))"`
2. Add a short excerpt of the table to `tests/sheets.py` and the expected prices to
   `test_parse_rlm_prices`.
3. Extend the parser that is closest to the layout, or add a function to `PARSERS`.
4. `pytest` must read all excerpts.
