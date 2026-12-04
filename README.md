# Power BI Finance Portfolio

**Miguel Baldera** · Finance & Data Analyst · 🌐 [morinocox.github.io](https://morinocox.github.io)
FP&A · Variance analysis · Forecasting · SAP FICO · Power BI · Python automation

Finance dashboards built end to end in Power BI, from synthetic data generation (Python) to the data model
(star schema, DAX) and the report design. Every project answers the questions a CFO or FP&A team asks
every month, not just "what happened" but **why** and **where we will land**.

> All data is synthetic and generated with Python. No client or employer data is used in this repository.

---

## Projects

### 01 · P&L Performance & Variance Analysis
[![P&L Command Center](01-pnl-variance/images/01-executive-summary.png)](01-pnl-variance/)

Actual vs Budget vs Forecast for a fictional industrial distributor (3 business units, 4 countries, 2024–2026).
Full income statement driven by a single DAX measure, net income variance bridge, decomposition tree to the
root cause, and a full-year outlook.

**Key techniques:** disconnected layout table for the P&L · dynamic format strings · like-for-like budget
comparison · time intelligence · drillthrough · custom dark theme
→ [See the project](01-pnl-variance/)

### 02 · Accounts Receivable & 13-Week Cash Forecast
[![Receivables Command Center](02-ar-cashflow/images/01-ar-overview.png)](02-ar-cashflow/)

Aging, DSO and customer risk for the same distributor (120 customers, 4,374 invoices), plus a 13-week cash
forecast against a minimum-cash policy. Billing ties to project 01's revenue, so both reports tell one story.

**Key techniques:** point-in-time AR balances · role-playing date with `USERELATIONSHIP` · dynamic aging buckets ·
DSO vs target · running cash balance with funding gap · credit-limit risk · drillthrough
→ [See the project](02-ar-cashflow/)

### 03 · Insurance Broker Management Dashboard (in Spanish)
[![Cumbre Broker de Seguros](03-broker-seguros/images/01-cartera.png)](03-broker-seguros/)

Built in Spanish for a small insurance broker that runs everything on a manual Excel file: portfolio, upcoming
renewals, unpaid installments, commissions owed by insurers and claims ratio by insurer (2,100 clients,
9,383 policies, ARS with monthly inflation). Light navy + coral theme.

**Key techniques:** renewal pipeline with disconnected windows (30/60/90 days) · point-in-time balances ·
role-playing dates with `USERELATIONSHIP` · arrears aging · claims ratio · client drillthrough
→ [See the project](03-broker-seguros/)

### 04 · Sales Performance & Forecast (SQL Server + Power BI)
[![Sales Command Center](04-sales-performance/images/01-home.png)](04-sales-performance/)

Price-volume-mix, margin by customer and a rolling forecast for the same distributor, with a real data layer:
raw extracts land in SQL Server, six data-quality rules reject 54 bad rows, and a star schema with a
**Slowly Changing Dimension Type 2** keeps each sale with the account manager who owned the customer at the time.
Net sales reconcile to project 01's revenue to the cent.

**Key techniques:** SQL staging → data quality → star schema → reporting views · SCD Type 2 · price-volume-mix
bridge · self-writing narrative measure · SVG sparklines in DAX · metric switch with dynamic format strings ·
rolling forecast vs budget · drillthrough
→ [See the project](04-sales-performance/)

---

## Tools

Power BI Desktop (PBIP / TMDL / PBIR) · DAX · Power Query (M) · SQL Server (T-SQL) · Python (pandas, NumPy) · Git

## Repository structure

```
powerbi-finance-portfolio/
├── 01-pnl-variance/     P&L performance & variance analysis
├── 02-ar-cashflow/      accounts receivable & 13-week cash forecast
├── 03-broker-seguros/   insurance broker management dashboard (Spanish)
├── 04-sales-performance/ sales performance & forecast (SQL Server data layer)
├── theme/               shared Power BI theme (Andes Dark Fintech)
└── README.md
```

Each project folder is a Power BI project (`.pbip`). Open it with Power BI Desktop and point the
`DataFolder` parameter to the project's `data` folder. Project 04 reads from SQL Server instead: see its README.

## Contact

[Portfolio](https://morinocox.github.io) · [LinkedIn](https://www.linkedin.com/in/miguel-baldera/) · [Email](mailto:balderamiguelar@gmail.com)
