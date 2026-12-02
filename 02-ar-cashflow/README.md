# Accounts Receivable & 13-Week Cash Forecast — Power BI

**Andes Industrial Supply S.A.** (fictional company) · 2024–2026 · USD
120 customers · 4,374 invoices · 4 countries · 3 business units · 13 weeks actual + 13 weeks forecast

> All data in this project is synthetic and was generated with Python (`scripts/gen_ar.py`).
> It does not come from, and does not resemble, any real client.
> Billing ties to the net revenue of [project 01 (P&L Variance)](../01-pnl-variance), so both reports tell one story.

![AR overview](images/01-ar-overview.png)

| Customer Risk | Cash Forecast |
|---|---|
| ![](images/02-customer-risk.png) | ![](images/03-cash-forecast.png) |
| **Customer Detail (drillthrough)** | |
| ![](images/04-customer-detail.png) | |

---

## The business problem

The CFO and the treasury team need to answer, every week:

1. **How much are customers holding, and how old is it?** Open AR, aging buckets, DSO against target.
2. **Who is the risk?** Which customers are late, over their credit limit, or concentrate the balance?
3. **Will we have enough cash?** Where does the 13-week forecast fall below the minimum cash policy, and by how much?

## Key findings (as of Nov 30, 2026)

| # | Finding | Impact |
|---|---|---|
| 1 | **DSO rose from ~51 to 72 days between June and October 2026** and is still at 65 days vs a 50-day target | ~$1.8M of extra cash tied up in receivables |
| 2 | **Brazil holds 40% of open AR** ($3.15M of $7.97M) and pays ~20 days late on average | Same country that missed the 2025 budget in project 01 |
| 3 | **One customer explains most of the 90+ bucket:** Grupo Petrolero Huasteca has $1.15M open on disputed invoices, 3.5× its credit limit | 90+ days AR is $0.77M (9.6% of AR) |
| 4 | **Top 10 customers hold 60% of open AR**; 18 customers are over their credit limit | Concentration and credit-control risk |
| 5 | **Cash drops below the $2.5M minimum for 4 weeks** (year-end bonus, holiday collections slowdown, annual income tax) — lowest point $1.71M in the week of Jan 18 | **$0.79M funding gap** to cover with a credit line or faster collections |
| 6 | **12 invoices ($291K) are more than a year past due** across 8 customers, never collected or written off | Candidates for a bad-debt provision |

## Report pages

| Page | What it answers |
|---|---|
| **AR Overview** | KPI cards (AR balance, past due %, DSO vs target, AR over 90 days) · DSO trend · aging profile · billing vs collections · aging by country |
| **Customer Risk** | Customer exposure table (open AR, past due, max days past due, credit used, payment behavior) · top 10 customers · exposure vs days-late scatter |
| **Cash Forecast** | Cash today, lowest projected balance, weeks below minimum, funding gap · 13 weeks actual → 13 weeks forecast vs minimum cash · flows by category · weekly inflows vs outflows |
| *Customer Detail (drillthrough)* | Open invoices of one customer, oldest first, with billing/collections history and payment behavior |

## Data model

Two star schemas in one model.

```
                    DimDate
            (active) │  ┆ (inactive: PaidDate)
DimCustomer ── FactInvoices ── DimBusinessUnit
                     │
                 DimRegion

DimWeek ── FactCash ── DimCashCategory

DimAgingBucket (disconnected) → drives the aging buckets
```

## Techniques used

- **Point-in-time balances:** AR at any date is rebuilt from invoices (invoiced on or before the date, unpaid at that
  date), so the aging and DSO can be seen for any past month-end, not just today
- **Role-playing date with `USERELATIONSHIP`:** billing by invoice date (active relationship) and collections by
  payment date (inactive relationship) on the same calendar
- **Disconnected bucket table** to age receivables dynamically (Current, 1-30, 31-60, 61-90, 90+)
- **DSO** with the count-back method on the last 90 days of billing, against a target
- **Running cash balance** with a minimum-cash policy line, lowest week, weeks below minimum and funding gap
- Customer concentration (`TOPN` / `RANKX`), credit-limit utilization, amount-weighted days late
- Conditional formatting driven by DAX color measures, drillthrough, sync slicers
- Power Query with a folder-path **parameter**; synthetic data in **Python** (pandas / NumPy) with embedded
  business events

## Repository structure

```
02-ar-cashflow/
├── README.md
├── data/                  CSV files (invoices, customers, weekly cash, dimensions)
├── scripts/gen_ar.py      synthetic data generator
├── dax/measures.dax       all DAX measures
├── images/                screenshots
├── AR_CashFlow.pbip       Power BI project (open this file)
├── AR_CashFlow.Report/    report definition (PBIR)
└── AR_CashFlow.SemanticModel/  semantic model (TMDL)
```

## About me

**Miguel Baldera** — Finance & Data Analyst. Financial planning and analysis, SAP FICO, Power BI and process
automation (Python, RPA). [Portfolio](https://morinocox.github.io) · [LinkedIn](https://www.linkedin.com/in/miguel-baldera/)

## How to open it

1. Install [Power BI Desktop](https://powerbi.microsoft.com/desktop/) (free).
2. Clone or download this repository and open `AR_CashFlow.pbip`.
3. In Power Query, set the `DataFolder` parameter to the full path of this project's `data` folder, then click **Refresh**.
