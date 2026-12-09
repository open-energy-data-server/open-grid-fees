# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Excerpts of real price sheets 2026, as extracted by open_grid_fees.extract.pdf_text."""

ROWS_WRAPPED = """
  Spannungsebene                     < 2.500 h/a                  ≥ 2.500 h/a
                                Leistungspreis Arbeitspreis Leistungspreis Arbeitspreis
  Hochspannung (HS)                   5,13         5,21          134,04       0,05
  Umspannung Hoch-/Mittelspannung
                                     10,11         5,79          134,23       0,82
  (USp. HS/MS)
  Mittelspannung (MS)                10,96         6,46          134,52       1,52
"""

NET_AND_GROSS = """
                 < 2.500 h/a                      > 2.500 h/a
  Mittelspannung 32,88 39,13 3,11  3,70  89,31  106,28 0,86  1,02
  Umspannung     39,25 46,71  5,76  6,85  178,20  212,06 0,21  0,25
  Niederspannung 72,54 86,32 5,16  6,14  137,33  163,42 2,57  3,06
"""

DAILY_POWER_PRICES = """
  Netzebene der Entnahmestelle Jahresbenutzungsdauer < 2.500 h Jahresbenutzungsdauer > = 2.500 h
                       Tagesleistungspreis Arbeitspreis Tagesleistungspreis Arbeitspreis
  Hochspannung         0,01528767  4,94  0,32079452  0,48
"""

ARTICLE_IDS = """
  Artikel-ID 1-01-3-001 Leistungspreis  17,30 €/kW/Jahr 0,04739726€/kW/Tag
  Artikel-ID 1-01-3-002 Arbeitspreis  4,80 ct/kWh 0,04800000€/kWh
  Artikel-ID 1-01-3-003 Leistungspreis  129,15 €/kW/Jahr 0,35383562€/kW/Tag
  Artikel-ID 1-01-3-004 Arbeitspreis  0,32 ct/kWh 0,00320000€/kWh
"""

# one table per band, with a letterhead beside the table
BANDS = """
                 Benutzungsdauer < 2.500 h/a     GmbH & Co. KG
   Entnahme       Leistungspreis in €/kW*a Arbeitspreis in Ct/kWh
   Mittelspannung              26,66               5,22  99087 Erfurt
   Umspannung                                            HRA 503835
                               27,87               6,14
   in Niederspannung                                     USt-IDNr. DE
                 Benutzungsdauer ≥ 2.500 h/a     Gesellschafter:
   Entnahme       Leistungspreis in €/kW*a Arbeitspreis in Ct/kWh
   Mittelspannung             143,72               0,53  Sitz: Erfurt
   Umspannung                                            HRB 510722
                              161,21               0,81
   in Niederspannung
"""

TRANSPOSED = """
                                        Entnahme: < 2.500 h/a Entnahme: ≥ 2.500 h/a
                                        Einheit  netto  brutto  netto  brutto
  Umspannung Hochspannung/Mittelspannung
  Arbeitspreis                          Cent/kWh  4,48  5,33  0,76  0,90
  Leistungspreis                        EUR/kW/a  8,40  10,00  101,41  120,68
"""

INCLUDING_TRANSFORMATION = """
             Hochspannung
                                14,92         4,12      105,36        0,50
             einschl. Umspannung
             Mittelspannung     16,80         4,63      118,34        0,57
             Mittelspannung
                                18,36         5,05      129,16        0,62
             einschl. Umspannung
             Niederspannung     30,46         5,70      140,53        1,29
"""


# RheinNetz: labels below their rows of prices
LABELS_BELOW = """
        Jahresbenutzungsdauer                        < 2.500 h/a                       ≥ 2.500 h/a

        Hochspannung                                 12,34             3,17            79,01             0,51
                                                     14,67             3,58            87,15             0,68
        Hochspannung mit Umspannung auf MS
                                                     21,41             4,56           103,84             1,26
        Mittelspannung
                                                     23,09             5,82           143,67             1,00
        Mittelspannung mit Umspannung auf NS
                                                     33,36             7,40           172,43             1,84
        Niederspannung
        Entgelte zzgl. gesetzlicher Abgaben und Umlagen sowie gesetzlicher Umsatzsteuer.
        Bei Netzanschlusspunkt in der Mittelspannung und niederspannungsseitiger Messung werden die bei der Messung nicht erfassten Verluste durch einen
"""


# EWE NETZ: article numbers with prices per day and in EUR/kWh
ARTICLE_IDS_DAILY = """
Artikel-ID [1-01-5] Mittelspannung
        Jahresbenutzungsdauerstunden <2500 h/a
          Artikel-ID [1-01-5-001] Leistungspreis                                  0,03147945 €/kW*Tag
          Artikel-ID [1-01-5-002] Arbeitspreis                                    0,03100000 €/kWh
        Jahresbenutzungsdauerstunden >=2500 h/a
          Artikel-ID [1-01-5-003] Leistungspreis                                  0,18421918 €/kW*Tag
          Artikel-ID [1-01-5-004] Arbeitspreis                                    0,00870000 €/kWh
"""


# SWM Infrastruktur: the unit stands between the article number and the price
ARTICLE_IDS_UNIT_FIRST = """
 13,05  €/kW/a 1-01-3-001 Jahresleistungspreissystem Hochspannung Jahresbenutzungsdauerstunden <2500 h/a Leistungspreis €/(kW*Tag) 0,03575342000
  3,97  ct/kWh 1-01-3-002 Jahresleistungspreissystem Hochspannung Jahresbenutzungsdauerstunden <2500 h/a Arbeitspreis €/kWh 0,03970000000
 104,97 €/kW/a 1-01-3-003 Jahresleistungspreissystem Hochspannung Jahresbenutzungsdauerstunden >=2500 h/a Leistungspreis €/(kW*Tag) 0,28758904000
  0,29  ct/kWh 1-01-3-004 Jahresleistungspreissystem Hochspannung Jahresbenutzungsdauerstunden >=2500 h/a Arbeitspreis €/kWh 0,00290000000
"""


# Leitungspartner: the wrapped label reaches into the column of the first price
LABEL_OVERLAPS_PRICES = """
    Hochspannungsnetz
                    13,31   4,24   107,78  0,46
    einschl. Umspannung
    Mittelspannungsnetz 15,38 4,97 118,71  0,84
"""
