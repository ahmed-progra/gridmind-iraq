# GridMind Iraq electricity data

## من أين يبدأ الفريق؟

لتجربة التنبؤ، افتحوا ملف `erbil_sample_daily.csv`. كل صف يمثل مجموع الطاقة المستهلكة في يوم واحد لعينة من 130 منزلاً في أربيل، بوحدة كيلوواط ساعة. للتنبؤ لكل منزل، استخدموا `erbil_household_daily.csv`. تعرض ملفات وزارة الكهرباء والإحصاء الضائعات والمبيعات حسب منطقة التوزيع، ويعرض ملف EIA الاتجاهات السنوية للعراق. سجلات أربيل يومية، ولذلك يمكن استخدامها لتوقع استهلاك الغد. تحديد ساعة الذروة يحتاج إلى قراءات داخل اليوم.

**تنبيه جودة البيانات:** تأكدنا من مطابقة قراءات الكهرباء للملف المنشور. وجدنا تناقضات في طقس محطة أربيل، منها متوسط حرارة خارج نطاق الحدين الأدنى والأعلى في 163 تاريخاً. استخدموا ملف طقس NASA لأربيل عند ربط الاستهلاك بالطقس، واقرؤوا تقرير التحقق.

**Verification update, 27 November 2026.** Read [the verification report](VERIFICATION.md) before using the Erbil station weather. For historical weather analysis, join `erbil_sample_daily.csv` to `weather_Erbil.csv` by date. The latter provides independent gridded estimates. The station's original values and a separate quality-flag table are included for research.

## Which file should the team open?

| Project question | File in data/ | What one row represents |
|---|---|---|
| How much electricity will the Erbil sample use tomorrow? | erbil_sample_daily.csv | One day across 130 households. The sum is in kWh. |
| How does usage vary between households? | erbil_household_daily.csv | A household and day. The source calls the anonymous household identifier PlantNumber. |
| How does local weather relate to usage? | erbil_station_daily.csv | One weather profile on one date. Join to household records using **both date and weather_variant**. |
| How has Iraqi electricity changed since 1980? | eia_national_trends.csv | One national estimate per measure and available year. Energy uses TWh and generating capacity uses GW. |
| Which fuels and technologies contribute? | eia_iraq_electricity.csv | One EIA source record for Iraq. Use PRODUCT, ACTIVITY and UNIT together. Unit conversions and overlapping fuel categories repeat some quantities. EIA describes the international series as estimates. Preserve NOTE for additional details. |
| Where are distribution losses reported? | distribution_balances.csv | One reporting area, subtotal or total for a year, 2021–2024. Filter row_type before aggregating. Loss including internal use is reported separately from loss excluding it. Loss percentages use a 0–100 scale. |
| How can we show this on a map? | gridmap_2022.csv and iraq_governorates.geojson | Join on shapeName. The 2022 map has 18 areas. The statistics cover 15. The three Baghdad distribution areas have been summed once. Blank values identify areas outside the table's coverage. |
| How do official totals compare? | official_sector_indicators.csv and quarterly_generation_imports.csv | Official annual indicators and six published quarterly observations. In the 2024 workbook, footnote 3 groups imports with investment generation, and Kurdistan transfers have their own row. Comparing this imports indicator directly to international trade can misstate imports. |
| Which other statistics can we use? | official_table_index.csv | Search by topic, then open the corresponding file in official_workbooks/. Includes generation methods, station counts, designed capacity, electricity sales by sector and per-person sales. Original worksheets retain notes and reporting boundaries. Figures can recur across editions. |
| What did Iraqi researchers measure in transformers? | transformer_oil_samples.csv | Eight published oil samples with concentrations in ppm and the authors’ fault classes. Sample numbers indicate printed row order. The paper does not associate these rows with dates or individual assets. Table 3 transcription and adaptation distributed under CC BY-SA 4.0. See sources.csv for attribution. |
| How do weather and sunlight vary by city? | weather_Baghdad.csv, weather_Basra.csv, weather_Erbil.csv, weather_Mosul.csv | NASA POWER daily gridded estimates for one point per city, 2015–2025. T2M is air temperature in °C, RH2M is relative humidity in %, and ALLSKY_SFC_SW_DWN is sunlight reaching the surface in kWh/m²/day. These support solar-resource studies. Actual PV output requires a generation meter. |

## Working with the readings

The Erbil data cover 1 January 2020 through 17 June 2025. The source authors, Truska Jaf and Ibrahim Ismael Hamarash, calculated daily energy from cumulative meter readings and estimated about 2% of daily values using neighboring weeks. The released workbook has no row-level imputation flag. This limits evaluation against strictly observed targets because the imputation used information from the following week. All 471 zero readings are preserved. A zero alone cannot establish an outage. The sample total describes these homes only.

All 259,350 household/date keys are unique. The published workbook contains more than one weather profile on six dates. The two-column join preserves every original combination. For a next-day model, use past consumption, known calendar features and weather forecasts available at prediction time. Same-day observed weather is appropriate for retrospective analysis. Evaluate on later dates after training on earlier dates.

The distribution accounts describe energy available for sale, internal use, losses and billed sales. They support regional comparisons. Synchronized feeder input and downstream meter readings would be needed to balance an individual feeder. Equipment-health trends need dated measurements from the same asset. The eight oil samples support a demonstration of measured features and published labels. Full equipment fault histories, verified maintenance tickets and hourly grid demand remain gaps in this package.

For GridCopilot, retain the file, location, reporting period, metric and unit with each answer. For example, the Iraqi 2024 sector table reports 67,468,788 MWh sold, while the distribution balance table preserves its finer precision of 67,468,787.8 MWh. Source definitions and geographic coverage can differ across EIA, federal reporting and the Erbil sample.

## Source files and validation

sources.csv gives the primary links, including the Erbil source under CC BY 4.0. The household, weather and sample-total files are adaptations of Erbi-Red 2 (version 1). The official Excel files are publisher originals. boundary_metadata.json records the map vintage and license. inventory.csv gives record counts and file hashes for the data and workbooks. UTF-8 CSVs open in Excel or Python.
