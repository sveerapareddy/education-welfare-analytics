# Education & Public Welfare Analytics Dashboard

[**Open the dashboard**](https://sveerapareddy.github.io/education-welfare-analytics/) · [**Streamlit + SQL**](https://sravani-education-welfare.streamlit.app/) · [Read the analysis](docs/analysis.md) · [Check the sources](docs/sources.md) · [View the test runs](https://github.com/sveerapareddy/education-welfare-analytics/actions)

**Could an education programme in Andhra Pradesh rely on mobile delivery alone?** The state estimate for women aged 15–49 who personally use a mobile phone was 64.1%, close to India’s 63.6%. Within the state, the urban estimate was 76.7% and the rural estimate was 57.5%. That 19.2 percentage point gap makes the case for testing an offline option alongside mobile lessons.

[![Dashboard comparing urban and rural estimates in Andhra Pradesh](https://sveerapareddy.github.io/education-welfare-analytics/dashboard.png)](https://sveerapareddy.github.io/education-welfare-analytics/)

[Mobile screenshot](https://sveerapareddy.github.io/education-welfare-analytics/mobile.png) · [Streamlit screenshot](https://sveerapareddy.github.io/education-welfare-analytics/streamlit.png)

## What the data show

| Indicator for women aged 15–49 | NFHS-5 gap | NFHS-6 gap | Change in gap size |
|---|---:|---:|---:|
| Personal mobile phone use | +26.5 | +19.2 | 7.3 pp narrower |
| At least ten years of schooling | +16.9 | +17.5 | 0.6 pp wider |
| Ever used the internet | +18.5 | +15.4 | 3.1 pp narrower |
| Personal use of a bank or savings account | +7.1 | −1.3 | 5.8 pp narrower |

A gap is urban minus rural in percentage points (pp). A negative number means the rural estimate was higher. To measure narrowing, compare how far each estimate is from zero. This matters for banking, where the higher estimate changed sides.

The dashboard also reports school attendance history for girls and women aged six and older, and health coverage for households. Each measure has its own population. For health coverage, two official tables disagree about the earlier state total. The dashboard therefore shows the latest round only. [See the audit and definitions](docs/sources.md).

## Explore the dashboard

- **Urban & rural** compares estimates within a survey round. Select a row for its definition, values, planning implication and original PDF page.
- **Change over time** compares the size of each gap between NFHS-5 and NFHS-6.
- **State vs India** compares overall, urban or rural figures in NFHS-6. The national estimate includes Andhra Pradesh.
- **Download CSV** exports the current comparison with the population, units and source links. Open Sources to inspect all figures.

The [GitHub Pages dashboard](https://sveerapareddy.github.io/education-welfare-analytics/) runs entirely in your browser. The [Streamlit app](https://sravani-education-welfare.streamlit.app/) adds a filterable SQL explorer with downloadable query results. Expand **Explore the underlying SQL results** below the chart to try it. Both versions read the same reviewed extracts. The static version also runs offline once downloaded.

## Reproduce the work

Use Python 3.12 with SQLite 3.37 or later. From a terminal on macOS or Linux, run these commands.

```sh
git clone https://github.com/sveerapareddy/education-welfare-analytics.git
cd education-welfare-analytics
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python analytics.py --db outputs/analysis.sqlite
python dashboard.py --out outputs/site
python -m streamlit run app.py
```

On Windows, activate the environment with `.venv\Scripts\Activate.ps1` in PowerShell. Open `outputs/site/index.html` for the portable version. The database command preserves any existing file that differs. Use a fresh output path after changing the extract.

<details>
<summary>Offline Streamlit setup on a Mac with Apple silicon</summary>

Use a copy of the project and Python 3.12 on macOS 15 or later. The [offline installation workflow](https://github.com/sveerapareddy/education-welfare-analytics/actions/workflows/macos.yml) tests a clean install when dependencies change. Maintainers can also run it on demand. While online, sign in to GitHub, download the `macos-arm64-python312` artifact from a successful run and extract it into `outputs/wheels/` in the project. The artifact expires after one day.

With the same revision and an activated virtual environment, run these commands from the project root.

```sh
(cd outputs/wheels && shasum -a 256 -c SHA256SUMS)
python -m pip install --no-index --find-links=outputs/wheels -r requirements.txt
python -m pip check
python -m streamlit run app.py
```

For the charts alone, save the [standalone dashboard](https://sveerapareddy.github.io/education-welfare-analytics/) as HTML. It works without Python.

</details>

## How the project works

| Stage | Implementation |
|---|---|
| Collection | [State estimates](data/andhra_pradesh_nfhs.csv) and [benchmarks](data/nfhs6_benchmarks.csv) transcribed from public NFHS tables with indicator and PDF page references |
| Cleaning | [pandas validation](analytics.py) normalizes labels and rejects duplicates, missing groups, flags, inconsistent source references and invalid percentages |
| Storage and analysis | [SQLite schema and views](sql/analysis.sql) store tenths of a percentage point, pair observations by area and calculate changes. An independent pandas comparison checks the output. |
| Presentation | [Streamlit](app.py) and the [HTML exporter](dashboard.py) share one [interactive dashboard](dashboard.html) |
| Quality checks | [Tests](tests) cover validation, signed gaps, reversals, published totals and browser interactions. The [workflow](.github/workflows/publish.yml) checks both versions before deployment. |

The analysis uses **51 published percentages**. Thirty describe five comparable state measures across two rounds. Twenty-one give national benchmarks and current state household coverage. No person-level data, confidential records, credentials or unpublished administrative data are used.

## Interpretation and attribution

The National Family Health Survey is published by the Ministry of Health and Family Welfare, Government of India, and the International Institute for Population Sciences. [NFHS-5](https://www.nhm.gov.in/uhc-day/Session%202/NFHS-5%20State%20Factsheet%20Compendium_Phase-I%20%281%29.pdf#page=16) covers 2019–21 nationally and labels the Andhra Pradesh phase 2019–20. [NFHS-6](https://nhm.gov.in/New-Update-2025-26/NFHS-6-factsheet.pdf#page=31) covers 2023–24.

These are descriptive comparisons of survey groups. The published tables cannot establish causation, individual access to multiple services, or statistical significance. Ever using the internet does not establish the ability to attend an online class.

**[Sravani Veerapareddy](https://github.com/sveerapareddy)** · Independent portfolio project developed with AI assistance for implementation and testing. The interpretations are independent of the survey publishers and the Government of Andhra Pradesh.
