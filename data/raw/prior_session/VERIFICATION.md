# GridMind Iraq source verification

**27 November 2026.** The electricity values checked below reproduce the named publishers’ releases. The main data-quality problem is the historical weather attached to the Erbil household study. Use the independent NASA POWER series for historical weather analysis of this sample. For next-day forecasting, use weather available when the forecast would have been made.

| Data checked | How it was checked | Result |
|---|---|---|
| Erbil electricity | Matched the original workbook’s SHA-256 fingerprint to the publisher’s file metadata. Compared every household ID, date and kWh value to its CSV row. Independently recomputed daily totals. | 259,350 matching records, 130 households every day, 1,995 matching daily totals within 0.00000001 kWh. Zero duplicate household/date pairs. All 471 zero values appear in the source. |
| Erbil station weather | Rejoined every household row to its date and weather variant and compared all 19 fields with the source workbook. Tested within-day ranges and repeated profiles across years. | The export is faithful. The original contains internally inconsistent ranges and repeated weather profiles. Details below. |
| EIA national electricity | Downloaded the EIA international annual electricity CSV again. Compared every original field of every Iraq row and checked unit equivalence in the compact export. | 3,584 matching source records from 1980–2025. All 275 national trend values matched. One billion kWh equals one TWh. One million kW equals one GW. EIA describes these international figures as estimates compiled from multiple sources. |
| Iraqi official workbooks | Downloaded each of the 18 files again from Iraq’s Statistics and GIS Authority. | All 18 were byte-for-byte identical to the files in the ZIP. This confirms the published versions. Individual measurements behind government reports have not been independently audited. |
| Distribution and sector indicators | Compared 89 distribution rows and 48 annual indicator entries to their original cells. Checked sales, internal use, losses, percentages and reporting-area sums for 2021–2024. | All comparisons passed. The 2024 detailed table gives 67,468,787.8 MWh sold. The annual indicator rounds this to 67,468,788 MWh. The annual imports indicator includes investment generation as defined by footnote 3. |
| Quarterly statistics | Re-read Table 8 in each of the two original reports. Checked the quarter headings, MWh units and both values in each selected quarter. | All 12 quantities match. Six selected quarters are included, with a gap at 2024-Q2. |
| Map | Compared the geometry to the publisher’s versioned 2022 snapshot and checked each map row against its contributing 2022 distribution areas. | 15 governorates carry reported statistics. The three outside the table’s coverage have blank values. The map uses historical boundaries. |
| NASA weather | Queried all four city points again and compared every date and value for temperature, humidity and solar radiation. | 16,072 matching city-days. Each city has 4,018 dates in 2015–2025. The values are gridded estimates and describe outdoor conditions. |
| Transformer samples | Compared the eight rows to Table 3 on printed page 650 of the University of Babylon researchers’ paper, including the column headings and labels. | All 64 numeric entries and eight class labels match. The small published sample has no per-row asset ID or timestamp with which to establish a fault history. |

## Erbil source limitations

The authors describe meter-derived consumption and report filling about 2% of the daily values using neighboring weeks. They did not identify those rows in the release. The verification establishes agreement with the released workbook. It cannot independently establish meter calibration or identify which individual values were estimated.

The cleaned station file contains 2,003 date/profile combinations for 1,995 dates. Six dates have multiple weather profiles. Across the 19 weather fields, only 735 distinct full profiles appear. Of these, 726 appear identically in more than one calendar year. The reason for the repetition could not be established from the release.

On 892 distinct dates, at least one mean for temperature, humidity, pressure, wind speed or gust falls outside its reported minimum and maximum. This affects temperature on 163 dates and pressure on 791 dates. For example, on 28 January 2020 the workbook reports a mean temperature of 12.99 °C and a maximum of 11.10 °C. These conflicts are present in the published data.

**Using the flags.** Join `erbil_station_quality_flags.csv` to the station file on `date` and `weather_variant`. A range-conflict field of 1 means the published minimum ≤ mean ≤ maximum test failed. The solar checks flag eight profiles with a mean above the maximum and five with a maximum above 5 in the source column’s scale. The latter is a screening threshold chosen for this audit. `distinct_years_with_exact_profile` counts the calendar years in which all 19 values match exactly. Passing these checks alone does not establish weather accuracy.

## Primary sources

- [Erbil household data and the authors’ explanation of imputation](https://data.mendeley.com/datasets/hppjx6bmw3/1)
- [EIA international data and estimation methodology note](https://www.eia.gov/international/data/)
- [Iraqi environmental statistics tables](https://cosit.gov.iq/ar/env-stat/envi-stat) and [electricity projects tables](https://cosit.gov.iq/ar/63-stat-ar/194-industrial-electr-water)
- [NASA POWER daily API](https://power.larc.nasa.gov/docs/services/api/temporal/daily/) and [geoBoundaries Iraq metadata](https://www.geoboundaries.org/api/current/gbOpen/IRQ/ADM1/)
- [Iraqi transformer study, Table 3](https://inass.org/wp-content/uploads/2025/10/2026013139-2.pdf)

The direct workbook URLs, quarterly report links and city-specific NASA queries are in `sources.csv`.
