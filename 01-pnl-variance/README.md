# P&L Performance & Variance Analysis — Power BI

**Andes Industrial Supply S.A.** (fictional company) · 2024–2026 · USD
Actual vs Budget vs Forecast (9+3) · 3 business units · 4 countries

> All data in this project is synthetic and was generated with Python (`scripts/gen_pl.py`).
> It does not come from, and does not resemble, any real client.

![Executive summary](images/01-executive-summary.png)

| P&L Statement | Variance Drivers |
|---|---|
| ![](images/02-pnl-statement.png) | ![](images/03-variance-drivers.png) |
| **Full-Year Outlook** | **Account Detail (drillthrough)** |
| ![](images/04-full-year-outlook.png) | ![](images/05-account-detail.png) |

---

## The business problem

The CFO of a mid-size industrial distributor needs to answer, every month, in one place:

1. **Are we on budget?** Where are we ahead or behind, by P&L line, business unit and country?
2. **Why?** Which drivers explain the gap — volume, price, input costs, overheads?
3. **Where will we land?** How does the latest forecast compare with the budget for the full year?

Before this report, the answer lived in three Excel files and took two days to consolidate after each close.

## Key findings

| # | Finding | Impact |
|---|---|---|
| 1 | **2025 missed budget by 35% at Net Income** ($1.72M vs $2.65M) | Revenue −$1.45M vs budget |
| 2 | **Brazil explains 85% of the 2025 revenue miss** (−$1.23M) after losing a key distributor in Q2 | Recovery visible through 2026 |
| 3 | **Gross margin fell from 43.7% (H1-25) to 39.1% (H2-25)** due to a steel/resin cost spike | Materials line is the largest COGS variance |
| 4 | **2026 is back on track:** Net Income YTD Nov $2.09M vs $2.12M budget (−1%) | Jan-26 price increase + re-based budget |
| 5 | **The Q4-26 forecast underestimated freight:** Oct–Nov freight was $515K vs $387K forecast (+33%) | Revenue beat the forecast but profit did not |

## Report pages

| Page | What it answers |
|---|---|
| **Executive Summary** | KPI cards (Revenue, Gross Margin %, EBITDA, Net Income) vs budget and prior year · monthly trend Actual / Budget / Forecast · Net Income variance bridge |
| **P&L Statement** | Full income statement with subtotals and margins, Actual vs Budget vs Prior Year, with favorable/unfavorable highlighting |
| **Variance Drivers** | Variance by business unit × country, by account, and a decomposition tree to drill from total variance to the root cause |
| **Full-Year Outlook** | Forecast vs Budget for the full year, actuals + forecast months on one timeline |
| *Account Detail (drillthrough)* | Monthly detail for any account, reached by right-click from any page |

## Data model

Star schema, one fact table at month × account × business unit × country × scenario grain (~19K rows).

```
                 DimDate
                    │
DimAccount ── FactFinancials ── DimBusinessUnit
                    │      │
            DimScenario   DimRegion

PLLayout (disconnected) → drives the P&L statement rows and subtotals
```

**Sign convention:** revenue is positive and costs are negative, so every subtotal is a simple sum, and a
positive variance is always favorable (for both revenue and cost lines).

## Techniques used

- **Disconnected layout table + one DAX measure** to render a full P&L with subtotals (Gross Profit, EBITDA, EBIT,
  EBT, Net Income) and margin % rows, instead of one hard-coded measure per line
- **Dynamic format strings** to show amounts and percentages in the same matrix column
- **Like-for-like comparisons:** the budget is automatically cut at the last closed actual month
- Time intelligence (prior year, YTD), variance and variance % measures
- Conditional formatting for favorable / unfavorable variances
- Waterfall (variance bridge), decomposition tree, drillthrough, report-page tooltips, bookmarks, sync slicers
- Power Query with a folder-path **parameter**, so the report can be pointed to a new data source in one step
- Synthetic data generation in **Python** (pandas / NumPy) with seasonality and embedded business events

## Repository structure

```
01-pnl-variance/
├── README.md
├── data/                 CSV files (fact, dimensions, P&L layout)
├── scripts/gen_pl.py     synthetic data generator
├── dax/measures.dax      all DAX measures
├── images/               screenshots
├── PnL_Variance.pbip     Power BI project (open this file)
├── PnL_Variance.Report/  report definition (PBIR)
└── PnL_Variance.SemanticModel/  semantic model (TMDL)
```

## About me

**Miguel Baldera** — Finance & Data Analyst. Financial planning and analysis, SAP FICO, Power BI and process
automation (Python, RPA). [Portfolio](https://morinocox.github.io) · [LinkedIn](https://www.linkedin.com/in/miguel-baldera/)

## How to open it

1. Install [Power BI Desktop](https://powerbi.microsoft.com/desktop/) (free).
2. Clone or download this repository and open `PnL_Variance.pbip`.
3. In Power Query, set the `DataFolder` parameter to the full path of this project's `data` folder, then click **Refresh**.
