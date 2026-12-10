## What changes

<!-- e.g. adds the price sheets 2027 of Netze Duisburg GmbH -->

## Checklist

- [ ] `open-grid-fees check` passes
- [ ] for new price sheets: `open-grid-fees fetch` and `open-grid-fees build` read the
      expected fees (`rlm_levels` and `slp` in `data/price_sheets.csv`)
- [ ] for parser changes: a test with an excerpt of the sheet in `tests/sheets.py`, and
      `pytest` passes
