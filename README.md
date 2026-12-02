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

### 02 · Accounts Receivable & Cash Flow · *coming soon*

### 03 · Sales Performance & Forecast · *coming soon*

---

## Tools

Power BI Desktop (PBIP / TMDL / PBIR) · DAX · Power Query (M) · Python (pandas, NumPy) · Git

## Repository structure

```
powerbi-finance-portfolio/
├── 01-pnl-variance/     P&L performance & variance analysis
├── theme/               shared Power BI theme (Andes Dark Fintech)
└── README.md
```

Each project folder is a Power BI project (`.pbip`). Open it with Power BI Desktop and point the
`DataFolder` parameter to the project's `data` folder.

## Contact

[Portfolio](https://morinocox.github.io) · [LinkedIn](https://www.linkedin.com/in/miguel-baldera/) · [Email](mailto:balderamiguelar@gmail.com)
