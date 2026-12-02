"""Synthetic P&L dataset for a fictional company: Andes Industrial Supply S.A.
Amounts in USD, P&L sign convention: revenue positive, expenses negative.
Scenarios: Actual (Jan-2024..Nov-2026), Budget (2024-2026), Forecast 9+3 (2026)."""
import numpy as np, pandas as pd, os

rng = np.random.default_rng(42)
OUT = os.path.join(os.path.dirname(__file__), "..", "data")
os.makedirs(OUT, exist_ok=True)

# ---------------- Dimensions ----------------
accounts = [
    # key, number, name, L1 section, L2 group, sort
    (1, 4000, "Product Sales", "Revenue", "Gross Revenue", 10),
    (2, 4100, "Service Revenue", "Revenue", "Gross Revenue", 11),
    (3, 4900, "Discounts & Returns", "Revenue", "Revenue Deductions", 12),
    (4, 5000, "Materials", "Cost of Goods Sold", "Direct Costs", 20),
    (5, 5100, "Direct Labor", "Cost of Goods Sold", "Direct Costs", 21),
    (6, 5200, "Freight In", "Cost of Goods Sold", "Direct Costs", 22),
    (7, 5300, "Manufacturing Overhead", "Cost of Goods Sold", "Overhead", 23),
    (8, 6000, "Salaries & Wages", "Operating Expenses", "Personnel", 30),
    (9, 6100, "Benefits & Payroll Taxes", "Operating Expenses", "Personnel", 31),
    (10, 6200, "Rent & Utilities", "Operating Expenses", "Facilities", 32),
    (11, 6300, "Marketing", "Operating Expenses", "Commercial", 33),
    (12, 6400, "Travel & Entertainment", "Operating Expenses", "Commercial", 34),
    (13, 6500, "IT & Software", "Operating Expenses", "G&A", 35),
    (14, 6600, "Professional Fees", "Operating Expenses", "G&A", 36),
    (15, 6700, "Freight Out", "Operating Expenses", "Commercial", 37),
    (16, 6800, "Other Operating Expenses", "Operating Expenses", "G&A", 38),
    (17, 7000, "Depreciation & Amortization", "Depreciation & Amortization", "D&A", 40),
    (18, 7100, "Interest Expense", "Interest", "Financial", 50),
    (19, 7900, "Income Tax", "Income Tax", "Tax", 60),
]
dim_acc = pd.DataFrame(accounts, columns=["AccountKey", "AccountNumber", "AccountName", "PLSection",
                                          "AccountGroup", "SortOrder"])
sec_sort = {"Revenue": 1, "Cost of Goods Sold": 2, "Operating Expenses": 3,
            "Depreciation & Amortization": 4, "Interest": 5, "Income Tax": 6}
dim_acc["PLSectionSort"] = dim_acc["PLSection"].map(sec_sort)
dim_acc["IsRevenue"] = (dim_acc["PLSection"] == "Revenue").astype(int)

bus = pd.DataFrame([(1, "Pumps & Valves", 1.00), (2, "Safety Equipment", 0.65), (3, "Field Services", 0.40)],
                   columns=["BusinessUnitKey", "BusinessUnit", "_w"])
regions = pd.DataFrame([(1, "Argentina", "Southern Cone", 1.00), (2, "Chile", "Southern Cone", 0.55),
                        (3, "Brazil", "Brazil", 0.85), (4, "Mexico", "North", 0.60)],
                       columns=["RegionKey", "Country", "Cluster", "_w"])
scen = pd.DataFrame([(1, "Actual", 1), (2, "Budget", 2), (3, "Forecast", 3)],
                    columns=["ScenarioKey", "Scenario", "ScenarioSort"])

months = pd.date_range("2024-01-01", "2026-12-01", freq="MS")
LAST_ACTUAL = pd.Timestamp("2026-11-01")
FCST_CUTOFF = pd.Timestamp("2026-09-01")  # 9+3 forecast built after Sep close

# Southern-hemisphere seasonality: weak Jan/Feb, strong Q4
season = {1: .82, 2: .86, 3: 1.00, 4: .98, 5: 1.02, 6: 1.00, 7: .97, 8: 1.01, 9: 1.03, 10: 1.07, 11: 1.10, 12: 1.14}
BASE_REV = 420_000  # monthly product sales for weight 1x1 in Jan-2024 (pre-season)


def actual_drivers(m, bu, rg):
    """Return dict of multipliers telling the story."""
    t = (m.year - 2024) * 12 + m.month - 1
    growth = 1.006 ** t                      # ~7.5%/yr organic
    d = {"vol": growth, "price": 1.0, "mat": 0.46, "fr": 0.035}
    if m.year >= 2026:
        d["price"] = 1.045                     # Jan-2026 price increase
    if rg == "Brazil" and m.year == 2025:     # Brazil lost a key distributor in 2025
        d["vol"] *= 0.86 if m.month >= 4 else 0.97
    if rg == "Brazil" and m.year == 2026:
        d["vol"] *= 0.93 + 0.01 * min(m.month, 7)  # gradual recovery
    if pd.Timestamp("2025-07-01") <= m <= pd.Timestamp("2025-12-01"):
        d["mat"] = 0.52                        # steel/resin cost spike H2-2025
    if m.year == 2026:
        d["mat"] = 0.485 if m.month <= 4 else 0.47
    if bu == "Field Services":
        d["mat"] *= 0.45                       # service-heavy BU, low materials
    if m >= pd.Timestamp("2026-08-01"):
        d["fr"] = 0.045                        # 2026 freight overrun (port congestion)
    return d


def budget_drivers(m, bu, rg):
    t = (m.year - 2024) * 12 + m.month - 1
    d = {"vol": 1.0065 ** t, "price": 1.0, "mat": 0.46, "fr": 0.035}
    if m.year == 2026:
        d.update(price=1.05, mat=0.48, vol=d["vol"] * 0.97)  # budget re-based after weak 2025
    if bu == "Field Services":
        d["mat"] *= 0.45
    return d


def build_lines(m, bu, bw, rg, rw, d, noise):
    s = season[m.month]
    n = lambda sd=0.03: (1 + rng.normal(0, sd)) if noise else 1.0
    prod = BASE_REV * bw * rw * s * d["vol"] * d["price"] * (0.55 if bu == "Field Services" else 1) * n()
    serv = BASE_REV * bw * rw * s * d["vol"] * (0.55 if bu == "Field Services" else 0.08) * n()
    gross = prod + serv
    disc = -gross * 0.025 * n(0.15)
    vals = {
        1: prod, 2: serv, 3: disc,
        4: -prod * d["mat"] * n(0.02),
        5: -gross * 0.11 * n(0.02),
        6: -prod * d["fr"] * n(0.08),
        7: -gross * 0.045 * n(0.03),
        8: -(gross * 0.09 + 18_000 * bw) * (1.0 + 0.05 * (m.year - 2024)) * n(0.01),
        9: -(gross * 0.09 + 18_000 * bw) * 0.32 * (1.0 + 0.05 * (m.year - 2024)) * n(0.01),
        10: -14_000 * rw * bw * n(0.02),
        11: -gross * 0.018 * (1.4 if m.month in (3, 9) else 1) * n(0.12),
        12: -gross * 0.008 * n(0.2),
        13: -6_500 * bw * rw * (1 + 0.12 * (m.year - 2024)) * n(0.03),
        14: -gross * 0.006 * (2.5 if m.month == 3 else 1) * n(0.25),
        15: -gross * d["fr"] * 0.6 * n(0.08),
        16: -gross * 0.007 * n(0.2),
        17: -9_000 * bw * rw * (1 + 0.04 * (m.year - 2024)),
        18: -4_200 * bw * rw * (0.9 if m.year == 2026 else 1),
    }
    ebt = sum(vals.values())
    vals[19] = -max(ebt, 0) * 0.35
    return vals


rows = []
for m in months:
    for _, b in bus.iterrows():
        for _, r in regions.iterrows():
            if m <= LAST_ACTUAL:
                for k, v in build_lines(m, b.BusinessUnit, b._w, r.Country, r._w,
                                        actual_drivers(m, b.BusinessUnit, r.Country), True).items():
                    rows.append((m, k, b.BusinessUnitKey, r.RegionKey, 1, v))
            for k, v in build_lines(m, b.BusinessUnit, b._w, r.Country, r._w,
                                    budget_drivers(m, b.BusinessUnit, r.Country), False).items():
                rows.append((m, k, b.BusinessUnitKey, r.RegionKey, 2, v))
fact = pd.DataFrame(rows, columns=["Date", "AccountKey", "BusinessUnitKey", "RegionKey", "ScenarioKey", "Amount"])

# Forecast 2026 (9+3): Jan-Sep = actuals, Oct-Dec = Q3-2026 run-rate x seasonality (management view)
act26 = fact[(fact.ScenarioKey == 1) & (fact.Date.dt.year == 2026)]
fc = act26[act26.Date <= FCST_CUTOFF].copy()
q3 = act26[(act26.Date >= "2026-07-01") & (act26.Date <= FCST_CUTOFF)]
q3avg = q3.groupby(["AccountKey", "BusinessUnitKey", "RegionKey"]).Amount.mean() / np.mean([season[i] for i in (7, 8, 9)])
fut = []
for mm in (10, 11, 12):
    tmp = q3avg.reset_index()
    tmp["Amount"] = tmp["Amount"] * season[mm] * 1.01  # small growth assumption
    # management assumed freight normalises in Q4 (it didn't)
    tmp.loc[tmp.AccountKey.isin([6, 15]), "Amount"] *= 0.82
    tmp["Date"] = pd.Timestamp(2026, mm, 1)
    fut.append(tmp)
fc = pd.concat([fc] + fut)
fc["ScenarioKey"] = 3
fact = pd.concat([fact, fc[fact.columns]], ignore_index=True)

fact["Amount"] = fact["Amount"].round(0).astype(int)
fact = fact.sort_values(["ScenarioKey", "Date", "BusinessUnitKey", "RegionKey", "AccountKey"])
fact["Date"] = fact["Date"].dt.strftime("%Y-%m-%d")

fact.to_csv(f"{OUT}/FactFinancials.csv", index=False)
dim_acc.to_csv(f"{OUT}/DimAccount.csv", index=False)
bus.drop(columns="_w").to_csv(f"{OUT}/DimBusinessUnit.csv", index=False)
regions.drop(columns="_w").to_csv(f"{OUT}/DimRegion.csv", index=False)
scen.to_csv(f"{OUT}/DimScenario.csv", index=False)
print(len(fact), "fact rows")
