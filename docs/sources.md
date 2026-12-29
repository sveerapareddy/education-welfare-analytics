# Sources and methods

The data come from public National Family Health Survey (NFHS) fact sheets published by India's Ministry of Health and Family Welfare and the International Institute for Population Sciences. The project uses aggregate percentages only. No individual records or internal government files are involved.

## Find the original numbers

The page links count from the first page of each PDF. The numbers beside the measure names are **indicator rows**. They change between rounds.

| Round and geography | PDF page | Indicator rows used |
|---|---|---|
| NFHS-5 · Andhra Pradesh | [16](https://www.nhm.gov.in/uhc-day/Session%202/NFHS-5%20State%20Factsheet%20Compendium_Phase-I%20%281%29.pdf#page=16) | 1 attendance, 16 schooling, 18 internet |
| NFHS-5 · Andhra Pradesh | [19](https://www.nhm.gov.in/uhc-day/Session%202/NFHS-5%20State%20Factsheet%20Compendium_Phase-I%20%281%29.pdf#page=19) | 122 banking, 123 mobile |
| NFHS-6 · Andhra Pradesh | [31](https://nhm.gov.in/New-Update-2025-26/NFHS-6-factsheet.pdf#page=31) | 7 coverage, 9 attendance, 12 schooling, 14 internet |
| NFHS-6 · Andhra Pradesh | [33](https://nhm.gov.in/New-Update-2025-26/NFHS-6-factsheet.pdf#page=33) | 92 banking, 93 mobile |
| NFHS-6 · India | [26](https://nhm.gov.in/New-Update-2025-26/NFHS-6-factsheet.pdf#page=26) | 7 coverage, 9 attendance, 12 schooling, 14 internet |
| NFHS-6 · India | [28](https://nhm.gov.in/New-Update-2025-26/NFHS-6-factsheet.pdf#page=28) | 92 banking, 93 mobile |

NFHS-5 ran nationally in 2019–21. The Phase I sheet labels Andhra Pradesh 2019–20, with [fieldwork from 2 July to 14 November 2019](https://www.nhm.gov.in/uhc-day/Session%202/NFHS-5%20State%20Factsheet%20Compendium_Phase-I%20%281%29.pdf#page=15). NFHS-6 ran nationally in 2023–24, with [Andhra Pradesh fieldwork from 28 June to 9 December 2023](https://nhm.gov.in/New-Update-2025-26/NFHS-6-factsheet.pdf#page=179).

## What each percentage measures

| CSV label | Population | What counts |
|---|---|---|
| `attendance` | Girls and women aged 6+ | Ever attended school, even if no longer enrolled |
| `schooling` | Women aged 15–49 | At least ten years of schooling |
| `internet` | Women aged 15–49 | Ever used the internet, regardless of frequency |
| `banking` | Women aged 15–49 | Has a bank or savings account she uses herself |
| `mobile` | Women aged 15–49 | Has a mobile phone she uses herself |
| `coverage` | Households | At least one usual member has coverage under a health insurance or financing scheme |

**Why coverage appears only for NFHS-6.** The original Andhra Pradesh NFHS-5 sheet reports 70.2% in row 12, confirmed in the [state report, Table 89](https://preview.dhsprogram.com/pubs/pdf/FR374/FR374_AndhraPradesh.pdf#page=164). The NFHS-6 sheet gives 80.2% in its earlier-round comparison column for row 7. The sources disagree, so the project excludes this trend. The current-round estimates support a comparison between Andhra Pradesh and India.

## Reproduce the data

1. Open the linked tables. Check the geography, population and wording. Transcribe the current round's Urban, Rural and Total cells to one decimal place. Keep the indicator number and PDF page with every record.
2. In [the state extract](../data/andhra_pradesh_nfhs.csv), enter a separate row for each area. Two rounds × five measures × three areas give 30 rows. Check the five earlier totals against the NFHS-6 comparison column. They agree.
3. In [the benchmark extract](../data/nfhs6_benchmarks.csv), keep all three estimates on one row. Six national measures and one Andhra Pradesh coverage measure give seven rows. None of the selected cells carries a small-sample or suppression flag. Treat any future suppressed value as missing, never zero.
4. From the project root, run `python analytics.py` in the project environment. For the state extract, [Pandas](../analytics.py) standardizes labels and checks for duplicates, missing combinations, invalid percentages and inconsistent source references. [SQLite](../sql/analysis.sql) stores values in tenths of a percentage point. The script checks SQL gaps and totals against Pandas. Run `python -m unittest discover -s tests` to repeat the local tests. Recheck the PDFs manually if a source changes.

## Read the comparisons

Subtract rural from urban to get a signed gap in percentage points. A negative value means the rural estimate is higher. Compare each gap's distance from zero to decide whether it narrowed or widened. Use the published total because urban and rural groups carry different survey weights.

India includes Andhra Pradesh. These surveys describe groups at two points in time. They cannot show whether the same women used several services, whether internet use supported learning or whether a household received a specific benefit. Percentage differences alone cannot establish statistical significance or a programme's impact.
