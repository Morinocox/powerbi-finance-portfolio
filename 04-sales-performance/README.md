# Sales Performance & Forecast — SQL Server + Power BI

**Andes Industrial Supply S.A.** (fictional company) · 2024–2026 · USD
20,086 sales lines · 40 products · 120 customers (162 versions) · 4 countries · 3 business units

> All data is synthetic, generated with Python (`scripts/gen_sales.py`). It is the same company as
> [project 01 (P&L)](../01-pnl-variance) and [project 02 (AR & cash)](../02-ar-cashflow): every invoice of project 02 is
> split into product lines, so **net sales reconcile to the P&L net revenue to the cent**.

![Home](images/01-home.png)

| Executive Overview | Price, Volume & Mix |
|---|---|
| ![](images/02-overview.png) | ![](images/03-price-volume-mix.png) |
| **Customers & Margin** | **Rolling Forecast** |
| ![](images/04-customers.png) | ![](images/05-forecast.png) |

---

## What's different in this project

1. **A real data layer in SQL Server.** Raw extracts land in a staging schema, six data-quality rules log and reject
   bad rows, a star schema is built with a **Slowly Changing Dimension Type 2** for customers, and Power BI reads
   only from reporting views.
2. **Price-volume-mix analysis.** Why revenue changed vs last year, product by product.
3. **A report that behaves like a web app, built only with native visuals and DAX:** a sparkline for every customer
   drawn as SVG by a DAX measure, a headline that rewrites itself with every filter, a metric switch (revenue /
   gross margin / units) and filter chips.

## Key findings (year to date, Jan–Nov 2026 vs Jan–Nov 2025)

| # | Finding | Impact |
|---|---|---|
| 1 | **Revenue +14.4% to $36.4M**: price +$1.85M, volume +$6.8M, **mix −$4.0M** | Sales grew in units, but toward cheaper products |
| 2 | **The mix shifted to PPE consumables** (gloves, glasses, vests), the lowest-margin category | The 2026 price increase is what keeps gross margin at 42.1% (+0.5 pp) |
| 3 | **Year-end landing $40.35M, +0.5% vs budget**, with December from the Q4 forecast | On track; gross margin landing 42.1% vs 42.0% budget |
| 4 | **54 bad rows caught in SQL before reaching the report** (25 duplicates, 10 zero/negative quantities, 8 unknown products, 6 missing dates, 5 unknown customers) | Without the rules, 2026 sales would be overstated by the duplicates |
| 5 | **27 accounts changed account manager in the Jul-2025 reorganization** (Brazil and Mexico) | SCD2 keeps each sale with the manager who owned the account at the time |

## Data flow

```
 Python generator ─► CSV extracts ─► sql/03  stg.*  (raw, as delivered)
                                         │
                                 sql/04  dq.Issue  (6 rules · rejected rows logged)
                                         │
                                 sql/05  dw.*  star schema
                                         │   DimCustomer = SCD Type 2 (ValidFrom / ValidTo / IsCurrent)
                                         │   FactSales → customer version valid on the invoice date
                                 sql/06  rpt.* views
                                         │
                                 Power BI (Import) ─► 5 pages + drillthrough
```

## Report pages

| Page | What it answers |
|---|---|
| **Home** | Self-writing summary, 4 KPIs with monthly trend lines, data-quality status, links to each section |
| **Executive Overview** | Metric switch (revenue / gross margin / units), filter chips, narrative headline, trend vs last year, by country and category |
| **Price, Volume & Mix** | Revenue bridge last year → this year (price, volume, mix, new, discontinued), price change by category |
| **Customers & Margin** | Customer table with a revenue sparkline per account, momentum (last 3 vs prior 3 months) and status, profitability map, 13 customers at risk |
| **Rolling Forecast** | Actual + forecast vs budget by month, year-end landing by business unit and country, margin landing |
| *Customer Detail* | Account history (SCD2 versions), monthly revenue, products bought (drillthrough) |

## DAX techniques

- **SVG sparklines in DAX:** monthly values turned into x,y coordinates with `CONCATENATEX` and returned as an
  `ImageUrl` measure, one per customer row in the table, no custom visuals
- **At-risk rule:** accounts with at least $50K in the prior 3 months whose last 3 months fell below 40% of that
- **Narrative measure:** builds the headline from the PVM effects, the category that gained the most share and the
  country with the biggest drop
- **Price-volume-mix** at product level with `ADDCOLUMNS` / `SUMX`, reconciling exactly to the revenue change
- **Prior year aligned to the last closed date** (`DATEADD` over the dates with data), so year-to-date comparisons are fair
- **Rolling forecast:** actual for closed months + forecast for open months (`KEEPFILTERS`)
- Metric switch with a **dynamic format string**, distinct counts on the business key (not SCD2 versions)

## Repository structure

```
04-sales-performance/
├── README.md
├── sql/                       01_create_database → 06_reporting_views (run in order)
├── data/                      CSV extracts used to build the SQL load script
├── scripts/                   gen_sales.py (data) · build_sql.py (SQL scripts)
├── dax/measures.dax           all DAX measures
├── images/                    screenshots
├── Sales_Performance.pbip     Power BI project (open this file)
├── Sales_Performance.Report/
└── Sales_Performance.SemanticModel/
```

## How to run it

1. Install **SQL Server Express** and **SQL Server Management Studio** (both free).
2. In SSMS, connect to `localhost\SQLEXPRESS` and run the scripts in `sql/` in order (01 → 06).
3. Open `Sales_Performance.pbip` in Power BI Desktop. If your instance has another name, change the `SqlServer`
   parameter in Power Query, then **Refresh**.

## Author

**Miguel Baldera** — Finance & Data Analyst. [Portfolio](https://morinocox.github.io) ·
[LinkedIn](https://www.linkedin.com/in/miguel-baldera/)
