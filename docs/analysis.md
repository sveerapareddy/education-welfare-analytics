# Should an education programme in Andhra Pradesh rely on mobile delivery?

**Keep a supported offline option in the next pilot.** In NFHS-6, 57.5% of rural women aged 15–49 had a mobile phone they used themselves, compared with 76.7% of urban women. This 19.2 percentage point gap was the largest of the five comparisons. The state average of 64.1% was close to India’s 63.6%, which illustrates how a statewide benchmark can obscure a local delivery constraint.

## What changed between surveys?

The [Andhra Pradesh extract](../data/andhra_pradesh_nfhs.csv) contains 30 estimates covering five measures, two rounds and three area labels. All ten urban–rural pairs have a published statewide total. Each total falls between the two area estimates. We use those totals directly because rural and urban populations carry different weights.

Gaps equal urban minus rural in percentage points (pp). The last column compares the **size** of each gap, regardless of which group had the higher estimate. NFHS-5 covers 2019–21 nationally and NFHS-6 covers 2023–24.

| Measure | NFHS-6 urban | NFHS-6 rural | NFHS-5 gap | NFHS-6 gap | Change in size |
|---|---:|---:|---:|---:|---:|
| Personal mobile phone use | 76.7% | 57.5% | +26.5 | +19.2 | 7.3 pp smaller |
| At least 10 years of schooling | 60.0% | 42.5% | +16.9 | +17.5 | 0.6 pp larger |
| Ever used the internet | 73.7% | 58.3% | +18.5 | +15.4 | 3.1 pp smaller |
| Ever attended school, females aged 6+ | 79.3% | 64.1% | +14.3 | +15.2 | 0.9 pp larger |
| Personal use of a bank or savings account | 91.5% | 92.8% | +7.1 | −1.3 | 5.8 pp smaller |

Four measures cover women aged 15–49. Across those four, the mean absolute gap fell from **17.25 to 13.35 pp**. Each measure counts once. This statistic describes the selected measures and cannot estimate how many women face several barriers. The school attendance measure uses a different age group and stays out of this calculation.

- **Internet use rose faster in rural areas.** The rural estimate rose 42.9 pp and the urban estimate rose 39.8 pp. Having ever used the internet tells us little about reliable access during a scheduled class.
- **Schooling improved in both areas.** The estimate for ten years of schooling rose 8.2 pp in rural areas and 8.8 pp in urban areas. The small widening warrants monitoring.
- **The banking gap changed direction.** Rural women had the higher estimate in NFHS-6. The signed change was −8.4 pp, while the distance between groups declined by 5.8 pp. Account use alone cannot establish whether benefits arrived.

## Welfare coverage requires a separate comparison

In NFHS-6, 91.9% of Andhra Pradesh households reported at least one usual member covered by a health insurance or financing scheme, compared with 60.2% nationally. Within the state, rural coverage was 95.1% and urban coverage was 85.2%. These are household figures. They cannot establish individual coverage or link benefits to schooling.

We excluded the coverage trend. The original NFHS-5 table gives a state total of **70.2%**, while the NFHS-6 retrospective column gives **80.2%** for the earlier round. Resolve this discrepancy with the publisher before reporting change. See the [benchmark extract](../data/nfhs6_benchmarks.csv) and [source notes](sources.md).

## What to measure in the pilot

1. Offer downloadable lessons alongside an assisted or printed option. Before launch, ask about reliable device access during class hours and data affordability. Compare the share completing the first lesson among all enrolled learners by delivery mode and area.
2. Offer assisted welfare enquiries alongside mobile self-service. Track the share of enquiries resolved on first contact by channel. Report aggregate counts and denominators only.

These are proposals to test. The surveys describe different samples at two points in time. Published, rounded percentages provide neither individual overlap nor the survey design information needed here to test statistical significance. Differences cannot establish programme effects.

## Reproduce the comparisons

From the repository root, run `python analytics.py --db outputs/analysis.sqlite`. Open the resulting database in SQLite and run the following queries.

```sql
SELECT measure, gap_5, gap_6, absolute_change_pp, trend
FROM gap_changes
ORDER BY ABS(gap_6) DESC;

SELECT survey, COUNT(*) AS measures, ROUND(AVG(ABS(gap)), 2) AS mean_gap_pp
FROM survey_gaps
WHERE measure IN ('mobile', 'schooling', 'internet', 'banking')
GROUP BY survey
ORDER BY survey;
```
