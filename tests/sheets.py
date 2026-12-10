# SPDX-FileCopyrightText: Open Grid Fees Contributors
#
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Excerpts of real price sheets of German DSOs, as extracted by
open_grid_fees.extract.pdf_text, used as test cases. The price sheets are published by
the DSOs; the excerpts hold only the tables a parser reads."""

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


# Regionetz: net and gross prices side by side
SLP_NET_AND_GROSS = """
       Haushaltsbedarf, landwirtschaftlicher Bedarf, gewerblicher Bedarf und sonstiger Bedarf
                                    Grundpreis           Arbeitspreis
          Netz- oder Umspannebene
                                netto [€/a] brutto* [€/a] netto [ct/kWh] brutto* [ct/kWh]
       Niederspannung            41,65     49,56      9,32       11,09
"""


# Stadtwerke Northeim: the energy price before the base price
SLP_ENERGY_FIRST = """
          Entgelte für die Entnahme ohne Leistungsmessung
                                                       Arbeitspreis Grundpreis
                Entnahme ohne Leistungsmessung
                                                        ct/kWh €/a
                Niederspannung (NS)                     5,21  60,00
"""


# Netze ODR: special tariffs and a column of credits before the standard row
SLP_SPECIAL_ROWS_FIRST = """
        Netznutzungsentgelte für Entnahmestellen im Niederspannungsnetz ohne Leistungsmessung

                                                                Arbeitspreis    Grundpreis     Gutschrift

                           Art der Entnahmestelle             Netto   Brutto  Netto  Brutto  Netto  Brutto
                                                              Ct/kWh Ct/kWh  €/Jahr  €/Jahr  €/Jahr €/Jahr
         Speicherheizung Bestand 1)                            1,41   1,68     -       -      -       -

         Wärmepumpe Bestand 1)                                 4,15   4,94     -       -      -       -
         Ladestelle Elektromobilität Bestand 1)                4,15   4,94     -       -      -       -

         Öffentliche Straßenbeleuchtung 2)                     5,28   6,28     -       -      -       -
         Steuerbare Verbrauchseinrichtungen nach §14a EnWG „Modul 1“ 3) s.u. 3) s.u. 3) s.u. 3) s.u. 3) 111,25 132,39

         Steuerbare Verbrauchseinrichtungen nach §14a EnWG „Modul 2“ 4) 2,35 2,80 -    -      -       -
         Steuerbare Verbrauchseinrichtungen nach §14a EnWG „Modul 3“ 5) Hochtarif 10,18 12,11 65,70 78,18 - -

         Steuerbare Verbrauchseinrichtungen nach §14a EnWG „Modul 3“ 5) Standardtarif 5,87 6,99 65,70 78,18
         Steuerbare Verbrauchseinrichtungen nach §14a EnWG „Modul 3“ 5) Niedrigtarif 2,35 2,80 65,70 78,18 - -

         übrige Kundenanlagen ohne Leistungsmessung („Standardnetzentgelt“) 5,87 6,99 65,70 78,18
"""


# Netze BW: the label wrapped around the prices, special tariffs below
SLP_WRAPPED_LABEL = """
                                         Grundpreis       Arbeitspreis
                                       €/a      €/a    Cent/kWh Cent/kWh
                Art der Entnahmestelle
                                      (netto) (brutto1) (netto) (brutto1)
                Entnahmestelle ohne registrierende
                                      80,00    95,20    7,21     8,58
                Lastgangmessung
                Entnahmestelle Speicherheizung - -      1,79     2,13
                Entnahmestelle Wärmepumpe -     -       4,50     5,36
                Entnahmestelle öffentliche
"""


# Netz Leipzig: a row for each price
SLP_ROWS = """

          Kunden ohne Leistungsmessung

          Haushalt und Gewerbe

                                     Einheit          netto           brutto
          Grundpreis                  EUR/a           75,00           89,25

          Arbeitspreis             Cent/kWh            4,29            5,11
"""


# naturenergie netze: the prices below their labels
SLP_ROWS_PRICES_BELOW = """
                                      Nettopreise           Bruttopreise

                                        €/Jahr                 €/Jahr
      Grundpreis
                                        90,00                  107,10
                                        Ct/kWh                Ct/kWh
      Arbeitspreis
                                         7,30                   8,69

"""


# Stromnetz Berlin: article numbers with net and gross prices
SLP_ARTICLE_IDS = """
   Kapitel 3.1.2 Entgelte des Grundpreis-/Arbeitspreissystems
   1-02-0-001 Grundpreis-/ Arbeitspreissystem Marktlokation Grundpreis für Arbeitspreissystem Grundpreis 33,36 39,70 €/a
            Arbeitspreis Standardlasttarifzeit (sonst. Verbrauch und Modul 1/3, § 14a EnWG) (Tarifzeit in Erläuterungen): Grundpreis-/
            Arbeitspreissystem Marktlokation der Kategorie sonst. Verbrauch (Marktlokation, die in keine andere Kategorie fällt) sowie für
   1-02-0-002                                                                              7,46     8,88 ct/kWh
"""


# EWE NETZ: the base price per day and the energy price in EUR/kWh
SLP_ARTICLE_IDS_DAILY = """
             Entgelte für Grundpreis-/ Arbeitspreissystem
                Marktlokation Grundpreis für Arbeitspreissystem
                                       Artikel-ID [1-02-0-001] Grundpreis                                      0,27945205 €/Tag
                Marktlokation der Kategorie sonstiger Verbrauch (Marktlokation, die in keine andere Kategorie fällt)

                                       Artikel-ID [1-02-0-002] Arbeitspreis                                    0,03200000 €/kWh
"""


# eneREGIO 2025: no base price, only the net and gross energy price
SLP_NO_BASE_PRICE = """
                                         Grundpreis          Arbeitspreis

                                       €/a       €/a     Cent/kWh  Cent/kWh
           Art der Entnahmestelle
                                      (netto)  (brutto)1  (netto)  (brutto)1
           Ohne registrierende
                                        -         -       12,97     15,43
           Lastgangmessung
           Speicherheizung 2 3          -         -       10,03     11,94
"""


# Hamburger Energienetze: annual and daily power prices side by side
BANDS_DAILY = """
      Benutzungsdauer < 2.500 h/a Jahresleistungspreis Tagesleistungspreis Arbeitspreis
      Entnahmespannungsebene         (informatorisch) (abrechnungsrelevant) (abrechnungsrelevant)
      Umspannung Höchst-/Hochspannung** 17,18 €/(kW*a) 0,04706849 €/(kW*d) 2,81 ct/kWh
      Hochspannung                   24,11 €/(kW*a) 0,06605479 €/(kW*d) 2,79 ct/kWh
      Umspannung Hoch-/Mittelspannung 28,15 €/(kW*a) 0,07712329 €/(kW*d) 1,92 ct/kWh
      Mittelspannung                 31,30 €/(kW*a) 0,08575342 €/(kW*d) 3,15 ct/kWh
      Umspannung Mittel-/Niederspannung 22,95 €/(kW*a) 0,06287671 €/(kW*d) 6,30 ct/kWh
      Niederspannung                 32,91 €/(kW*a) 0,09016438 €/(kW*d) 7,04 ct/kWh
      ** Entgelt des vorgel. Übertragungsnetzbetreibers 50Hertz Transmission GmbH
      Benutzungsdauer ≥ 2.500 h/a Jahresleistungspreis Tagesleistungspreis Arbeitspreis
      Entnahmespannungsebene         (informatorisch) (abrechnungsrelevant) (abrechnungsrelevant)
      Umspannung Höchst-/Hochspannung** 76,70 €/(kW*a) 0,21013699 €/(kW*d) 0,43 ct/kWh
      Hochspannung                   66,99 €/(kW*a) 0,18353425 €/(kW*d) 1,07 ct/kWh
      Umspannung Hoch-/Mittelspannung 31,77 €/(kW*a) 0,08704110 €/(kW*d) 1,78 ct/kWh
      Mittelspannung                 45,13 €/(kW*a) 0,12364384 €/(kW*d) 2,59 ct/kWh
      Umspannung Mittel-/Niederspannung 121,42 €/(kW*a) 0,33265753 €/(kW*d) 2,36 ct/kWh
      Niederspannung                 53,56 €/(kW*a) 0,14673973 €/(kW*d) 6,22 ct/kWh
      ** Entgelt des vorgel. Übertragungsnetzbetreibers 50Hertz Transmission GmbH
"""


# N-ERGIE: "Grundbetrag" instead of "Grundpreis", gross in brackets
SLP_BASE_AMOUNT = """
        Preisblatt 2: Netznutzungsentgelt für Kunden ohne registrierende Lastgangmessung
        (gültig ab 01.01.2026)
        Die Abwicklung der Netznutzung erfolgt entsprechend den Vorgaben des §12 StromNZV mittels standardisierter
        Lastprofile. In der Regel wird das Netzentgelt für Entnahmestellen bis zu einem Jahresverbrauch von bis zu 100.000
        kWh erhoben.
              Grundbetrag [€/a]             Arbeitspreis [ct/kWh]
                Netto (Brutto)                 Netto (Brutto)
               95,00 (113,05)                  5,96 (7,09)
"""


# SachsenNetze: "Jährlicher Grundpreis"
SLP_ANNUAL_BASE_PRICE = """
      Preise für Netznutzung  SLP  ab                           01.01.2026
      Entnahme aus der Netzebene Niederspannung für Standardlastprofilkunden ohne Leistungsmessung
                                                    netto         brutto**)
      1  Preise für Netznutzung
         Jährlicher Grundpreis                    30,00 EUR     35,70 EUR
         Arbeitspreis                              8,47 Ct/kWh  10,08 Ct/kWh
      2  Netzentgeltreduzierung beim Betrieb steuerbarer Verbrauchseinrichtungen gem. § 14a EnWG
         Pauschale Entgeltreduzierung je Marktlokation 130,75 EUR/Jahr 155,59 EUR/Jahr
"""


# Dessauer Stromversorgung 2024: prices graded by consumption, no standard tariff
SLP_CONSUMPTION_BANDS = """
      Jahresverbrauchsmenge        Grundpreise            Arbeitspreise
      ab          bis       Nettopreise Bruttopreise Nettopreise Bruttopreise
      kWh          kWh             in € pro Jahr          in ct pro kWh
      0          2.000        11,17       13,29     3,0868       3,67

      2.001       10.000       34,96       41,60     1,8975       2,26
      10.001       25.000       47,86       56,95     1,7684       2,10
"""


# e-regio Netz 2026: the energy price row first, then a § 14a tariff
SLP_ENERGY_ROW_FIRST = """
          Haushaltsbedarf, landwirtschaftlicher Bedarf,
          gewerblicher Bedarf und sonstiger Bedarf / SLP         netto
          Arbeitspreis                                         9,02 ct/kWh
          Grundpreis                                          80,30 Euro/a
          Entnahme durch steuerbare Verbrauchseinrichtungen nach § 14a EnWG und
          Speicherheizungen mit Inbetriebnahme vor dem 01.01.2024 netto
          Arbeitspreis                                         1,89 ct/kWh
          Grundpreis                                           0,00 Euro/a
"""


# EWV Hamm 2011: SLP prices per voltage level, no single standard tariff
SLP_PER_VOLTAGE_LEVEL = """
          Bedarfsart          Grundpreis  Arbeitspreis
                                 €/a       ct/kWh
                                 netto      netto
          Mittelspannung
                                 15,00      1,37
          Umspannung zur
                                 15,00      2,87
          Niederspannung
          Niederspannung
                                 15,00      4,27
"""


# TEN 2026: a row of net and a row of gross prices
SLP_NET_AND_GROSS_ROWS = """
          Preisart            Grundpreis in €/a Arbeitspreis in Ct/kWh
                                                                0358 2696 48
          Nettopreis                  87,60               5,56  BIC HYVEDEMM498
          Bruttopreis                104,24               6,62  Persönlich haftender
"""


# SWKiel Netz 2024: each label above its row, its abbreviation below
LABELS_AROUND_ROWS = """
       Nutzungsdauer           < 2500 h/Jahr               ≥ 2500 h/Jahr
       Entnahmespan-   Leistungspreis Arbeitspreis Leistungspreis Arbeitspreis
       nungsebene         (netto)        (netto)       (netto)       (netto)
       Hochspannung
                        2,55 €/kW/Jahr 0,83 ct/kWh  22,27 €/kW/Jahr 0,04 ct/kWh
       (HSP)
       Umspannung
                       12,29 €/kW/Jahr 2,06 ct/kWh  58,55 €/kW/Jahr 0,21 ct/kWh
       (HSP/MSP)
       Mittelspannung
                       21,52 €/kW/Jahr 3,54 ct/kWh  94,41 €/kW/Jahr 0,61 ct/kWh
       (MSP)
       Umspannung
                       47,97 €/kW/Jahr 5,42 ct/kWh 143,96 €/kW/Jahr 1,58 ct/kWh
       (MSP/NSP)
       Niederspannung
                       94,14 €/kW/Jahr 7,60 ct/kWh 188,67 €/kW/Jahr 3,82 ct/kWh
       (NSP)
"""


# Netze BW 2026: the real fees, then the hypothetical ones without the subsidy
HYPOTHETICAL_TABLE = """
                  Lastgangmessung
                                           T < 2.500 h/a        T >= 2.500 h/a
                                            m                    m
                                     Leistungspreis Arbeitspreis Leistungspreis Arbeitspreis
                                        €/kW     Cent/kWh    €/kW      Cent/kWh
            Hochspannungsnetz           16,51      5,27       141,51     0,27
            Umspannung Hoch -/Mittelspannung 17,19 5,49      147,36      0,28
            Mittelspannungsnetz         16,61      6,32      148,05      1,06
            Umspannung Mittel -/Niederspannung 16,52 6,26    146,49      1,06
            Niederspannungsnetz         18,64      7,49       171,87     1,36
           veröffentlichen, wie es sich ohne Berücksichtigung des reduzierten Übertragungsnetzentgelts er gäbe.
           Die nachfolgenden Entgelte dienen ausschließlich zu Informationszwecken und zeigen die Entgelte 2026,
           wenn es keinen Zuschuss zur anteiligen Finanzierung der Übertragungsnetzkosten in Höhe von
           6,5 Milliarden Euro in 2026 gegeben hätte.
                                                 Jahresleistungspreissystem
                Leistungspreissystem für
            Entnahmestellen mit registrierender
                                        Jahresbenutzungsdauer Jahresbenutzungsdauer
                  Lastgangmessung
                                           T < 2.500 h/a        T >= 2.500 h/a
                                            m                    m
                                     Leistungspreis Arbeitspreis Leistungspreis Arbeitspreis
                                        €/kW     Cent/kWh    €/kW      Cent/kWh
            Hochspannungsnetz           21,89      8,63      227,12      0,43
            Umspannung Hoch -/Mittelspannung 21,96 8,64      227,28      0,43
            Mittelspannungsnetz         22,29      8,66      207,02      1,27
            Umspannung Mittel -/Niederspannung 21,32 8,11    191,90      1,29
            Niederspannungsnetz         22,25      8,76      201,36      1,60
"""


# Netze Duisburg 2026: a second table with "Umspannung Mittel-/" above its row
LABEL_SLASH_ABOVE = """
                                                                    gende
          Spannungsebene        < 2.500 h/a         ≥ 2.500 h/a
                                                                  Netzentgelt-
                          Leistungspreis Arbeitspreis Leistungspreis Arbeitspreis reduktion
                            EUR/kWa   ct/kWh   EUR/kWa    ct/kWh    EUR/a
          Umspannung Mittel-/
          Niederspannung     12,77     6,75     135,38    1,84     -119,28
          (USp. MS/NS)
          Niederspannung (NS) 16,92    7,71     136,38    2,94     -119,28
"""


# Bielefelder Netz 2026: "Mittelspannung/" and the sign of a discount in the row
LABEL_CUT_AND_MINUS = """
                        Leistungspreis Arbeitspreis Leistungspreis Arbeitspreis Pauschale Netzent-
          Netzkunden mit                                          geltreduzierung
          Lastgangzählung [€/kW/a]  [Cent/kWh] [€/kW/a] [Cent/kWh]
                                                                      [€/a]
          Umspannung
          Mittelspannung/   13,67     6,07      132,15     1,33      -109,61
          Niederspannung
          Niederspannung    15,46     6,98      107,40     3,30      -109,61
"""


# ENERVIE Vernetzt 2026: "Umspannung Höchst-" above "/Hochspannung"
LABEL_SLASH_BELOW = """
           für Entnahme
           mit Leistungsmessung < 2.500 h/a            >= 2.500 h/a
                          Leistungspreis Arbeitspreis Leistungspreis Arbeitspreis
                            €/kWa         ct/kWh        €/kWa      ct/kWh
           Umspannung Höchst-
           /Hochspannung    17,18          2,81          76,70     0,43
           (HöS/HS)
           Hochspannung (HS) 17,72         4,00         117,67     0,01
           Umspannung Hoch-
           /Mittelspannung  21,31          4,48         129,98     0,14
           (HS/MS)
           Mittelspannung (MS) 24,82       5,52         145,25     0,70
"""


# NEW Netz 2026: "einschl." reaches into the column of the numbers
LABEL_EINSCHL_CUT = """
                                          Arbeitspreis             Arbeitspreis
                             Leistungspreis           Leistungspreis
             Entnahmestelle in
                                 €/kW        Ct/kWh      €/kW        Ct/kWh
             Mittelspannung einschl.
                                18,36         5,05      129,16        0,62
             Umspannung
             Niederspannung     30,46         5,70      140,53        1,29
"""


# Hamm 2010: a level without fees, with dashes
ROW_OF_DASHES = """
                                     < 2.500               >= 2.500
                               Vollbenutzungsstunden Vollbenutzungsstunden
                             Leistungspreis Arbeitspreis Leistungspreis Arbeitspreis
          Entnahmestelle:
                                €/kWa     Cent/kWh    €/kWa     Cent/kWh
          Hochspannungsnetz       -          -          -          -
          Umspannung zur
                                 5,52       1,46       36,66      0,21
          Mittelspannung
          Mittelspannungsnetz    7,97       2,01       49,62      0,34
          Umspannung zur
"""


# Bonn-Netz 2026: a table of net and one of gross prices
NET_AND_GROSS_TABLES = """
               Der Jahresleistungspreis und der Arbeitspreis richten sich nach der Jahresbenutzungsdauer und
               der jeweiligen Spannungsebene:
                                    Jahresbenutzungsdauer Jahresbenutzungsdauer
               Nettoentgelte
                                         < 2.500 h          ≥ 2.500 h
                                  Leistungspreis Arbeitspreis Leistungspreis Arbeitspreis
               Entnahme aus         €/(kW*a)  ct/kWh   €/(kW*a)  ct/kWh
               Umspannung HS/MS      24,89     4,84     140,11    0,23
               Mittelspannung (MS)   29,98     4,75     119,30    1,17
               Umspannung MS/NS      30,66     5,01     120,38    1,43
               Niederspannung (NS)   30,56     5,14     111,73    1,90
                                    Jahresbenutzungsdauer Jahresbenutzungsdauer
               Bruttoentgelte
                                         < 2.500 h          ≥ 2.500 h
                                  Leistungspreis Arbeitspreis Leistungspreis Arbeitspreis
               Entnahme aus         €/(kW*a)  ct/kWh   €/(kW*a)  ct/kWh
               Umspannung HS/MS      29,62     5,76     166,73    0,27
               Mittelspannung (MS)   35,68     5,65     141,97    1,39
               Umspannung MS/NS      36,49     5,96     143,25    1,70
               Niederspannung (NS)   36,37     6,12     132,96    2,26
"""


# N-ERGIE Netz 2026: Modul 1 and 2 with net and gross prices; SLP energy price 5,96 ct/kWh
MODULES_14A_TABLE = """
        Modul 1 (pauschale Netzentgeltreduzierung)
        Die Höhe der pauschalen Netzentgeltreduzierung (Modul 1) ist vom Netzbetreiber gemäß einer bundeseinheitlich geltenden
        Formel zu bilden und setzt sich zusammen aus einer sog. Bereitstellungsprämie und einer netzbetreiberindividuellen
        Stabilitätsprämie. Weitere Details sind der Festlegung der BNetzA (BK8-22/010-A) zu entnehmen.
                                           Netzentgeltreduzierung
              Pauschale Netzentgeltreduzierung* [€/a]
                                              Netto (Brutto)
        Steuerbare Verbrauchseinrichtung     111,93 (133,20)
        *Bei der Berechnung der Reduzierung wurde der AP in Höhe von 5,96 ct/kWh (Niederspannung
        ohne registrierender Lastgangmessung) verwendet.
        Die Höhe der pauschalen Netzentgeltreduzierung darf das Netznutzungsentgelt, welches vom Betreiber ohne pauschale
        Netzentgeltreduzierung an dem Zählpunkt zu entrichten wäre, nicht übersteigen. Ein negatives Netzentgelt ist nicht möglich.
        Modul 2 (prozentuale Arbeitspreisreduzierung)
        Diese Auswahlmöglichkeit besteht ausschließlich bei einer über einen separaten Zählpunkt (gesonderte Messeinrichtung nötig)
        erfassten SteuVE ohne registrierende Leistungsmessung. Bei Modul 2 erfolgt eine prozentuale Reduzierung des Arbeitspreises
        für den Verbrauch der SteuVE um 60 %, wobei auf den Arbeitspreis in der Niederspannung abgestellt wird.
                                           Arbeitspreis [ct/kWh]
              Prozentuale Arbeitspreisreduzierung*
                                              Netto (Brutto)
        Steuerbare Verbrauchseinrichtung      2,38 (2,83)
        *Reduzierung des AP in Höhe von 5,96 ct/kWh um 60 % (Niederspannung ohne registrierender
        Lastgangmessung)
"""


# EWE NETZ 2026: article numbers with a daily discount and EUR/kWh; SLP energy price 3,20 ct/kWh
MODULES_14A_ARTICLE_IDS = """
                                       Artikel-ID [1-02-0-015] Pauschale Reduzierung nach Modul 1 (BK6-22-300; BK8-22/010-A) -0,24994521 €/Tag
                                       Artikel-ID [1-02-0-016] Arbeitspreis nach Modul 2 (BK6-22-300; BK8-22/010-A) 0,01280000 €/kWh
"""


# Bonn-Netz 2025: a discount of 115,30 EUR/a, not the 115,15 EUR/a of the formula; SLP energy price 6,39 ct/kWh
MODULES_14A_DEVIATING = """
               Modul, wird Modul 1 als „Defaultmodul“ zur Anwendung gebracht.
                                                                Pauschale
               Entnahme ohne registrierende Grundpreis Arbeitspreis
                                                                Reduzierung
               Leistungsmessung (Niederspannung)
                                              €/a      ct/kWh     €/a
               Modul 1 – pauschale Reduzierung (netto) 74,95 6,39 -115,30
               Modul 1 – pauschale Reduzierung (brutto) 89,19 7,60 -137,21
               Modul 2 – reduzierter Arbeitspreis (netto) 0,00 2,56 –
               Modul 2 – reduzierter Arbeitspreis (brutto) 0,00 3,05 –
"""


# Bielefelder Netz 2026: Modul 1 as 'Pauschale Netzentgeltreduzierung' beside the RLM prices; SLP energy price 5,65 ct/kWh
MODULE_1_UNNAMED = """
                        Leistungspreis Arbeitspreis Leistungspreis Arbeitspreis Pauschale Netzent-
          Netzkunden mit                                          geltreduzierung
          Lastgangzählung [€/kW/a]  [Cent/kWh] [€/kW/a] [Cent/kWh]
                                                                      [€/a]
          Umspannung
          Mittelspannung/   13,67     6,07      132,15     1,33      -109,61
          Niederspannung
          Niederspannung    15,46     6,98      107,40     3,30      -109,61
"""


# Regionetz 2026: Modul 3 with labelled rows, net and gross; SLP energy price 9,32 ct/kWh
MODULE_3_LABELS = """
       Modul 1 (ganztägig) und
       Modul 3 - täglich 6:00 bis 16:30 Uhr und 20:15 bis 0:00 Uhr    9,32        11,09
       (Standardlasttarifstufe) **            41,65       49,56
       Modul 3 - täglich 0:00 bis 6:00 Uhr (Niedriglasttarifstufe) ** 2,42        2,88
       Modul 3 - täglich 16:30 bis 20:15 Uhr (Hochlasttarifstufe) **  13,98       16,64
"""


# MITNETZ Strom 2026: a header with the tariffs and a row of net and gross prices; SLP energy price 6,31 ct/kWh
MODULE_3_COLUMNS = """
          Die Anwendung der drei Tarifstufen nach Modul 3 erfolgt gem. nachfolgender Tabelle*:
                              Standardtarifstufe Hochlasttarifstufe Niedrigtarifstufe
          Preise
                                 ct/kWh       ct/kWh       ct/kWh
          Entnahme            Netto Brutto Netto Brutto Netto Brutto
          Niederspannung      6,31  7,51   12,62 15,02   0,69 0,82
"""


# Stadtwerke Bochum Netz 2026: Modul 3 without the standard tariff, below Modul 2,
# whose price of 40 % of the SLP energy price of 6,72 ct/kWh equals the NT
MODULE_3_WITHOUT_STANDARD = """
       Modul 1
                                                           € / Jahr  ct / kWh
       Netznutzungsentgelt Niederspannung                   80,00     6,72
                                                             Pauschaler Rabatt
       Modul 1 - Entgeltreduzierung
                                                                 € / a
       pauschal                                                 -117,63
                                                               Arbeitspreis
       Modul 2
                                                                ct / kWh
       Netznutzungsentgelt Niederspannung                        2,69
                                                           Hochtarif Niedertarif
       Modul 3 in Ergänzung zu Modul 1*
                                                           ct / kWh  ct / kWh
       Netznutzungsentgelt Niederspannung                   7,93      2,69
"""


# Stromnetz Berlin 2026: article numbers 1-02-0-017 and 1-02-0-018; SLP energy price 7,46 ct/kWh
MODULE_3_ARTICLE_IDS = """
            Arbeitspreis Hochlasttarifzeit nach Modul 3, § 14a EnWG (Tarifzeit in Erläuterungen): Grundpreis-/ Arbeitspreissystem
   1-02-0-017 Marktlokation nach Modul 3 der Festlegungen zu Netzentgelten für steuerbare Verbrauchseinrichtungen und steuerbare 13,94 16,59 ct/kWh
            Netzanschlüsse nach § 14a EnWG, BK6-22-300 und BK8-22/010-A
            Arbeitspreis Niedriglasttarifzeit nach Modul 3, §14a EnWG (Tarifzeit in Erläuterungen): Grundpreis-/ Arbeitspreissystem
   1-02-0-018 Marktlokation nach Modul 3 der Festlegungen zu Netzentgelten für steuerbare Verbrauchseinrichtungen und steuerbare 2,61 3,11 ct/kWh
            Netzanschlüssen nach § 14a EnWG, BK6-22-300 und BK8-22/010-A
"""


# Bielefelder Netz 2026: a cell of the ST over several lines, the quarters as a row of
# "Ja" and "Nein"
MODULE_3_WINDOWS_ROWS = """
          Niederspannung   2,26

          Modul 3 (zeitvariable Netzentgelte) 1)

          Gültigkeit der 3 Tarifstufen:

                           Q1        Q2        Q3        Q4

          Quartale      01.01.-31.03. 01.04.-30.06. 01.07.-30.09. 01.10.-31.12.

          Anwendung im
                            Ja       Nein     Nein       Ja
          Jahr 2026

          Arbeitspreis der 3 Tarifstufen:

                              Arbeitspreis
          Tarifstufen                             Uhrzeiten
                              [Cent/kWh]

                                                 00:00 – 00:45
          Standardtarif         5,65             05:30 – 16:45
                                                 19:45 – 00:00

          Hochtarif             8,48             16:45 – 19:45

          Niedertarif           0,92             00:45 – 05:30

"""


# AllgäuNetz 2026: a column per quarter, with a dash where Modul 3 does not apply
MODULE_3_WINDOWS_COLUMNS = """

                    steuerbare VE  gem. § 14a EnWG   (Modul  3) Standardtarif (ST)                    96,00                    114,24                    8,63                    10,27
                    steuerbare VE  gem. § 14a EnWG   (Modul  3) Hochlasttarif (HT)                    96,00                    114,24                    13,84                    16,47
                    steuerbare VE  gem. § 14a EnWG   (Modul  3) Niederlasttarif (NT)                    96,00                    114,24                    3,45                    4,11

                    Zeitfenster für Modul 3                    Quartal 1                   Quartal 2                Quartal 3                Quartal 4
                    Zeiten Hochlasttarif (HT)                    17:30  - 19:30                    -                    -                  17:30 - 19:30

                    Zeiten Niederlasttarif (NT)                    02:00  - 04:00                    -                    -                  02:00 - 04:00
                    in den restlichen Zeiträumen kommt der Standardtarif (ST) zur Abrechnung

"""


# Stadtwerke Mühlacker 2025: labels in the middle of cells of several lines
MODULE_3_WINDOWS_MIDDLE = """
          mit den drei Netzentgelttarifen werden kalenderjährlich festgelegt und gelten für das gesamte
          Netzgebiet. Der Gültigkeitszeitraum von Modul 3 darf auf einzelne Quartale beschränkt werden, muss
          aber in mindestens zwei Quartalen eines Jahres abgerechnet werden.
          Gemäß der Festlegung BK8-22-010-A erfolgt die Abrechnung von Modul 3 erstmalig ab dem
          01.04.2025.

          Gültigkeit der 3 Tarifstufen:

                      Q1         Q2         Q3         Q4
          Quartale 01.01.-31.03. 01.04.-30.06. 01.07.-30.09. 01.10.-31.12.
          2025        Ja         Nein       Nein       Ja

                         Arbeitspreis               Uhrzeiten
          Tarifstufe   Cent/kWh (netto) 1
                                                   00:30 - 01:15
                                                   07:30 - 11:45
          Standardtarif     12,39
                                                   13:45 - 16:45
                                                   18:30 - 22:00
                                                   00:00 - 00:30
                                                   11:45 - 13:45
          Hochtarif         17,20
                                                   16:45 - 18:30
                                                   22:00 - 00:00
          Niedrigtarif      1,24                   01:15 - 07:30
"""


# eneREGIO 2026: labels at the top of their cells
MODULE_3_WINDOWS_TOP = """

          Modul 3 - zeitvariable Netzentgelte

          Gültigkeitszeiträume der drei Tarifstufen

          Quartale
                                      Q1        Q2         Q3         Q4
                                  01.01. - 31.03. 01.04. - 30.06. 01.07. - 30.09. 01.10. - 31.12.
          2026                        Ja         Ja        Ja         Ja

                                            Arbeitspreis
                                                                 Zeiträume
          Art der Entnahmestelle
                                      Cent/kWh      Cent/kWh
                                       (netto)      (brutto)
          Standarttarif (ST)            8,72         10,38      07:30 - 12:45
                                                                14:00 - 17:30

                                                                19:45 - 21:45

          Hochtarif (HT)                15,50        18,45      12:45 - 14:00

                                                                17:30 - 19:45

          Niedrigtarif (NT)             3,49          4,15      00:00 - 07:30

                                                                21:45 - 24:00
"""


# Mittelhessen Netz 2026: several windows a line, the quarters as "Q1 bis Q4"
MODULE_3_WINDOWS_STATED = """
               Zeitvariable Netznutzungsentgelte
    Arbeitspreis HT                                   8,31 Ct/kWh  9,89 Ct/kWh

    Arbeitspreis ST                                   4,23 Ct/kWh  5,03 Ct/kWh

    Arbeitspreis NT                                   1,69 Ct/kWh  2,01 Ct/kWh

    Grundpreis                                         95,00 €/a    113,05 €/a

    pauschale Reduzierung                             -98,95 €/a   -117,75 €/a
    Q1 bis Q4
    HT-Zeiten: 17:00-20:00 Uhr | 22:00-23:00 Uhr
    NT-Zeiten: 11:00-15:00 Uhr | 23:00-06:00 Uhr
    ST-Zeiten: 06:00-11:00 Uhr | 15:00-17:00 Uhr | 20:00-22:00 Uhr
"""


# Stadtwerke Schwäbisch Hall 2026: the quarters in a sentence
MODULE_3_WINDOWS_SENTENCE = """
             Modul 3 (zeitvariables Netzentgelt)

             Modul 3 steht ausschließlich Verbrauchern mit Entnahme ohne Leistungsmessung mit einem
             intelligentem Messsystem und in Verbindung mit Modul 1 zur Verfügung und kommt erstmalig
             ab dem 01.04.2025 zur Abrechnung.

             Die drei Tarifstufen kommen nur im 1., 2. und 4. Quartal zur Abrechnung. Im 3. Quartal erfolgt
             die Abrechnung zum Standardtarif.

                                 Arbeitspreis    Zeiten
                                     [ct/kWh]
                                            07:00 - 10:00
                      Standardtarif    5,53 14:00 - 18:00
                                            20:00 - 22:00
                                            10:00 - 14:00
                         Hochtarif     8,14
                                            18:00 - 20:00
                                            00:00 - 07:00
                        Niedrigtarif   1,11
                                            22:00 - 00:00
"""


# Energie Waldeck-Frankenberg 2027: the cells fit two ways, the NT could be
# 00:00-06:30 or 15:00-06:30
MODULE_3_WINDOWS_AMBIGUOUS = """
          Die Abrechnung des zeitvariablen Netzentgelts erfolgt anhand der folgenden Tarifstufen in den
          ausgewiesenen Quartalen:

                                                  Arbeitspreis
                    Tarifstufe
                                                   Ct/kWh
                  Hochlasttarifstufe             10,27 (12,22)
                 Standardlasttarifstufe           5,91 (7,03)
                 Niedriglasttarifstufe            0,59 (0,70)

          Die ausgewiesenen Tarifstufen finden zu folgenden Zeiten Anwendung:

                Modul 3      1. Quartal 2. Quartal 3. Quartal 4. Quartal
                Quartale    (01.01 – 31.03) (01.04 – 30.06) (01.07 – 30.09) (01.10 – 31.12)
             Hochlastzeitfenster 11:00 bis 15:00 11:00 bis 15:00 11:00 bis 15:00 11:00 bis 15:00

                            06:30 bis 11:00 06:30 bis 11:00 06:30 bis 11:00 06:30 bis 11:00
            Standardlastzeitfenster
                            15:00 bis 00:00 15:00 bis 00:00 15:00 bis 00:00 15:00 bis 00:00
            Niedriglastzeitfenster 00:00 bis 06:30 00:00 bis 06:30 00:00 bis 06:30 00:00 bis 06:30

"""


# EAM Netz 2026: a window of the NT goes on in the next line
MODULE_3_WINDOWS_CUT = """
          Das Modul 3 kann vom Betreiber einer oder mehrerer steuerbarer Verbrauchseinrichtungen
          in Ergänzung zu Modul 1 ausgewählt werden. Dabei gelten folgende Rahmenbedingungen:
           Jede der oben aufgeführten Tarifstufen wird im Verlauf von 24 Stunden eines Tages min-
            destens einmal zur Anwendung gebracht.

           Die Hochlasttarifstufe (HT) kommt im Zeitraum von17 Uhr bis 22 Uhr zur Anwendung.
           Die Niedriglasttarifstufe (NT) kommt im Zeitraum von11 Uhr bis 15 Uhr sowie von23 Uhr
            bis 6 Uhr des Folgetages zur Anwendung.

           In den übrigen Stunden eines Tages kommt die Standardtarifstufe (ST) zur Anwendung.
"""
