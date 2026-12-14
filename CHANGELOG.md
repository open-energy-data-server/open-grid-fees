<!--
SPDX-FileCopyrightText: Open Grid Fees Contributors

SPDX-License-Identifier: CC-BY-4.0
-->

# Changelog

## 0.1.0 (2026-12-14)

- First version: RLM grid fees and SLP base and energy prices of the listed DSOs, DSOs
  and postcodes from the MaStR.
- A year may list several files of a DSO, e.g. one per voltage level.
- `data/metadata.json`: metadata of all files in the OEMetadata standard 2.0, linked
  to the Open Energy Ontology.
- Fees of controllable consumption devices under § 14a EnWG: the discount of Modul 1
  and the energy price of Modul 2, checked against the formula of the BNetzA, and the
  high and low energy prices of Modul 3, checked against the bounds of the BNetzA.
- `data/time_windows.csv`: the daily windows of the high and low tariff of Modul 3, per
  quarter, from clear layouts only.
- `open-grid-fees import` and `manual: true` in the list: sheets of DSOs that block
  automated downloads are downloaded in a browser and imported. The seven E.ON DSOs
  (Bayernwerk, Westnetz, SH Netz, E.DIS, LEW, Avacon, Syna) are imported so, with sheets
  from 2017 on.
- `open-grid-fees zenodo` and the workflow "Release dataset": each release archives the
  data files on Zenodo as a new version of one record.
- A column `carrier` (`electricity`) in the data files, so that gas grid fees can be
  added without changing the format.
