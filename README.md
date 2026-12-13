
# Manufacturing Line Productivity, Downtime and Operational Efficiency Analysis

**AnalystLab Africa | Experience Lab Internship Programme | Week 8 | Track 1: Data Analytics**
Author: Moses Oluwatosin Olusola

An end-to-end analysis of a soda bottling production line: data preparation, production efficiency, downtime analysis, operator and product performance, and an interactive Power BI dashboard.

---

## 1. Business problem

A soda bottling company wants to know how efficiently its line runs against the minimum expected batch time, which downtime factors cause the most delay, and whether operators and products differ in performance. This project answers six management questions:

1. How efficient is the line compared with the minimum expected production time?
2. Which downtime factors contribute most to delays?
3. Do operators differ in performance?
4. Are particular operators associated with specific operator-related error types?
5. Which products take longer relative to their minimum batch time?
6. What improvements could reduce downtime?

## 2. Dataset

Source: `Manufacturing_Line_Productivity.xlsx` (supplied by AnalystLab Africa), described in `data_dictionary_mlp.csv`.

| Table | Rows | Description |
|---|---|---|
| Line productivity | 38 | One row per production batch: date, product, batch ID, operator, start and end time |
| Products | 6 | Flavour, size and minimum batch time |
| Downtime factors | 12 | Factor description and whether it is classified as operator-related |
| Line downtime | 38 | Wide table: downtime minutes per batch, one column per factor |

Coverage: 29 August to 3 September 2024 (no production on 1 September), 4 operators (Charlie, Dee, Dennis, Mac), 6 products.

## 3. Repository structure

```
.
├── README.md
├── data/
│   ├── Manufacturing_Line_Productivity.xlsx      # raw workbook
│   └── data_dictionary_mlp.csv
├── scripts/
│   └── mlp_analysis.py                            # full pipeline (Tasks 1-5)
├── cleaned_data/
│   ├── clean_batches.csv                          # one row per batch
│   ├── downtime_long.csv                          # one row per batch and downtime factor
│   ├── dim_product.csv
│   ├── dim_factor.csv
│   ├── dim_operator.csv
│   └── MLP_Cleaned_and_Analysis.xlsx              # cleaned tables + all analysis outputs
├── dashboard/
│   ├── Week8_Manufacturing_Dashboard.pbix
│   ├── Week8_Dashboard_Build_Specification.pdf    # page layouts, DAX, validation values
│   └── screenshots/
└── report/
    └── Analytical_Report.pdf
```

Adjust the folder names to match your repository.

## 4. Method

**Data preparation (Task 1)**
- Checked for duplicate batch IDs, missing values, orphan keys and invalid downtime values. None found; all batch, product and factor IDs join cleanly.
- Read `Line downtime` with its header on row 2 and unpivoted it from wide to long format (one row per batch and factor): 61 records, 1,388 downtime minutes.
- Calculated duration as `(End - Start) mod 1440` minutes, which handles batches that cross midnight (batch 422148: 22:55 to 01:05 = 130 min).
- Joined batches to products, and downtime to factors and batches.

**Calculations**
- Excess time = actual duration - minimum batch time
- Production efficiency % = total standard time / total actual time x 100 (ratio of sums, not an average of batch percentages)
- Long-running batch = excess time above the mean plus one standard deviation (about 59.7 min)

**Assumptions**
- A blank downtime cell means no downtime was recorded for that factor. The source does not confirm this.
- Recorded downtime is not added to elapsed time, because elapsed time already includes it.

## 5. Key findings

| Metric | Result |
|---|---|
| Batches | 38 |
| Total actual / standard time | 3,858 min / 2,470 min |
| **Overall production efficiency** | **64.0%** |
| Total excess time = total recorded downtime | 1,388 min |
| Operator-related downtime | 776 min (55.9%) |

- **Leading causes:** Machine adjustment (332 min, 23.9%), machine failure (254 min, 18.3%) and inventory shortage (225 min, 16.2%) make up 58.4% of downtime. The top five factors make up 80.4%.
- **Long-running batches:** Six batches ran more than one standard deviation over the average excess; batch 422147 (CO-2L, 107 min over) is the worst.
- **Operators:** Efficiency ranges from 66.8% (Charlie) to 60.9% (Mac) over 8 to 11 batches each, with different product mixes. Mac accounts for 130 of the 160 batch-change minutes. These differences are small and are not a ranking of individuals.
- **Products:** CO-2L has the longest raw durations but is mid-table against its 98 min minimum. RB-600 is the weakest product with more than one batch (61.9%). OR-600 has a single batch, so its 44.4% is not a trend.
- **Reconciliation:** Recorded downtime equals excess time exactly in all 38 batches. There is no unexplained excess, but the downtime log could not be checked against an independent measure.

## 6. Dashboard

Power BI report with four pages:

| Page | Content |
|---|---|
| Production Overview | Batches, actual and standard time, efficiency, downtime KPIs; daily trends; batch detail table |
| Downtime Analysis | Pareto by factor, operator-related share, downtime by product, factor summary |
| Operator Performance | Batches, efficiency, average excess time, operator-error matrix, scorecard |
| Product Performance | Volume, actual vs minimum time, efficiency, downtime heat map, scorecard |

Data model: star schema with `Batches` and `Downtime` fact tables and `Dim_Product`, `Dim_Operator` and `Dim_Factor` dimensions (all one-to-many, single direction). The full DAX measure set, layout and validation values are in `Week8_Dashboard_Build_Specification.pdf`.

Screenshots: add images to `dashboard/screenshots/` and link them here.

## 7. How to run the analysis

Requirements: Python 3.9+, `pandas`, `numpy`, `openpyxl`.

```bash
pip install pandas numpy openpyxl
python mlp_analysis.py
```

Run the script from a folder containing `Manufacturing_Line_Productivity.xlsx`. It writes the cleaned CSVs and `MLP_Cleaned_and_Analysis.xlsx` to an `outputs/` folder.

To open the dashboard: open the `.pbix` in Power BI Desktop. If the data source path breaks, go to Transform data > Data source settings and point to the CSVs in `cleaned_data/`.

## 8. Limitations

- Only 38 batches over six days. Results describe this period and are not conclusive evidence of long-term performance.
- Operators handled different batch counts and products, so operator and product effects cannot be separated cleanly.
- "Operator-related" is a classification in the Downtime factors table. It does not show that a specific person was at fault.
- Emergency stop (factor 1) was never recorded, and blank downtime cells are assumed to mean none.
- No shift, machine or line-condition data was available, so day and shift effects were not analysed.

## 9. Recommendations

1. Investigate machine adjustment first (largest and most frequent cause), especially for RB-600 and CO-2L.
2. Pair preventive maintenance with raw material and packaging stock checks: machine failure and inventory shortage together are 34.5% of downtime.
3. Standardise batch changeovers with a checklist; batch change averages 32 min per event.
4. Use category-based coaching on calibration, label and coding errors rather than ranking operators.
5. Track the 2 L product against its own 98 min minimum.
6. Improve data capture: log emergency stops, record zero downtime explicitly and timestamp each downtime event.

## 10. Tools

Python (pandas, numpy), Excel, Power BI (Power Query, DAX).

## 11. Acknowledgement

Dataset and brief provided by AnalystLab Africa as part of the Experience Lab Internship Programme. #AnalystLabAfrica
