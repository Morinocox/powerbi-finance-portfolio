"""Synthetic sales lines for Andes Industrial Supply (dashboard 4).

Ties to the rest of the portfolio:
  * every invoice of dashboard 2 (02-ar-cashflow/data/FactInvoices.csv) is split into product lines whose
    net amounts add up to the invoice -> monthly net sales = dashboard 1 net revenue
  * line costs are scaled so monthly cost by country x business unit = dashboard 1 COGS (actual)
  * budget and forecast by month x country x business unit come from dashboard 1
Stories:
  * 2026 list-price increase (Pumps & Valves +7%, Safety +4%, Services +5%) -> price up, volume down
  * mix shift in 2026 toward low-margin PPE consumables
  * Brazil volume decline; a regional account-manager reorganization in Jul-2025 (SCD Type 2)
Also writes deliberately bad staging rows (duplicates, unknown codes, missing dates, zero/negative qty)
that the SQL data-quality step must catch.
"""
import sys
import numpy as np
import pandas as pd
from datetime import date

D1, D2, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
rng = np.random.default_rng(2026)

inv = pd.read_csv(f"{D2}/FactInvoices.csv", parse_dates=["InvoiceDate"])
cust = pd.read_csv(f"{D2}/DimCustomer.csv")
ff = pd.read_csv(f"{D1}/FactFinancials.csv", parse_dates=["Date"])
acc = pd.read_csv(f"{D1}/DimAccount.csv")

# ---------------- products ----------------
P = [  # code, name, category, BU, uom, list price 2024, cost ratio, base weight
    ("PV-101", "Centrifugal pump 2\"", "Centrifugal pumps", 1, "unit", 2850, .60, 3),
    ("PV-102", "Centrifugal pump 4\"", "Centrifugal pumps", 1, "unit", 5400, .60, 2),
    ("PV-103", "Multistage pump 6\"", "Centrifugal pumps", 1, "unit", 12800, .62, .8),
    ("PV-111", "Submersible pump 1.5 HP", "Submersible pumps", 1, "unit", 1950, .58, 2.5),
    ("PV-112", "Submersible pump 5 HP", "Submersible pumps", 1, "unit", 4300, .58, 1.5),
    ("PV-113", "Slurry pump 10 HP", "Submersible pumps", 1, "unit", 9900, .60, .7),
    ("PV-121", "Gate valve 2\"", "Industrial valves", 1, "unit", 420, .52, 5),
    ("PV-122", "Gate valve 6\"", "Industrial valves", 1, "unit", 1380, .52, 3),
    ("PV-123", "Ball valve 1\"", "Industrial valves", 1, "unit", 95, .50, 8),
    ("PV-124", "Ball valve 4\"", "Industrial valves", 1, "unit", 640, .50, 4),
    ("PV-125", "Butterfly valve 8\"", "Industrial valves", 1, "unit", 1120, .54, 2.5),
    ("PV-131", "Control valve 2\" pneumatic", "Control valves", 1, "unit", 3650, .48, 1.5),
    ("PV-132", "Control valve 4\" electric", "Control valves", 1, "unit", 7200, .48, .8),
    ("PV-141", "Mechanical seal kit", "Spare parts", 1, "kit", 180, .38, 6),
    ("PV-142", "Impeller replacement", "Spare parts", 1, "unit", 760, .40, 3),
    ("PV-143", "Gasket set", "Spare parts", 1, "set", 38, .35, 8),
    ("SE-201", "Nitrile work gloves (box 12)", "PPE consumables", 2, "box", 24, .70, 10),
    ("SE-202", "Safety glasses", "PPE consumables", 2, "unit", 9, .68, 9),
    ("SE-203", "Hard hat class E", "PPE consumables", 2, "unit", 32, .66, 7),
    ("SE-204", "Earplugs (box 200)", "PPE consumables", 2, "box", 46, .70, 6),
    ("SE-205", "High-visibility vest", "PPE consumables", 2, "unit", 14, .69, 7),
    ("SE-211", "Half-face respirator", "Respiratory", 2, "unit", 58, .55, 5),
    ("SE-212", "Filter cartridges (pair)", "Respiratory", 2, "pair", 22, .52, 7),
    ("SE-213", "SCBA breathing apparatus", "Respiratory", 2, "unit", 3900, .57, .8),
    ("SE-221", "Full-body harness", "Fall protection", 2, "unit", 210, .54, 4),
    ("SE-222", "Self-retracting lifeline", "Fall protection", 2, "unit", 690, .52, 2.5),
    ("SE-223", "Anchor point kit", "Fall protection", 2, "kit", 340, .50, 2),
    ("SE-231", "4-gas portable detector", "Gas detection", 2, "unit", 980, .45, 3),
    ("SE-232", "Fixed gas detection station", "Gas detection", 2, "unit", 6800, .46, .7),
    ("SE-233", "Calibration gas cylinder", "Gas detection", 2, "unit", 145, .42, 4),
    ("SE-241", "Lockout/tagout station", "Lockout & signage", 2, "kit", 420, .50, 2.5),
    ("SE-242", "Safety signage pack", "Lockout & signage", 2, "pack", 65, .48, 4),
    ("FS-301", "Pump installation", "Installation", 3, "hour", 95, .62, 5),
    ("FS-302", "Valve commissioning", "Installation", 3, "hour", 105, .62, 3),
    ("FS-311", "Preventive maintenance visit", "Maintenance", 3, "visit", 850, .60, 5),
    ("FS-312", "Annual maintenance contract", "Maintenance", 3, "month", 2400, .58, 3),
    ("FS-321", "Safety inspection & certification", "Inspection", 3, "visit", 1250, .55, 3),
    ("FS-322", "Gas detector calibration service", "Inspection", 3, "unit", 120, .52, 4),
    ("FS-331", "Emergency repair", "Emergency repair", 3, "hour", 145, .64, 2.5),
    ("FS-341", "Operator safety training", "Training", 3, "day", 1400, .50, 2),
]
prod = pd.DataFrame(P, columns=["ProductCode", "ProductName", "Category", "BusinessUnitKey", "UnitOfMeasure",
                                "ListPrice2024", "CostRatio", "W"])
prod["ProductKey"] = range(1, len(prod) + 1)
CR = {"Centrifugal pumps": .67, "Submersible pumps": .66, "Industrial valves": .63, "Control valves": .56,
      "Spare parts": .52, "PPE consumables": .74, "Respiratory": .61, "Fall protection": .58, "Gas detection": .50,
      "Lockout & signage": .56, "Installation": .30, "Maintenance": .27, "Inspection": .26, "Emergency repair": .34,
      "Training": .22}
prod["CostRatio"] = prod.Category.map(CR)
FILLER = {1: "PV-143", 2: "SE-202", 3: "FS-301"}   # cheapest item per BU, used to close each invoice

# list price index (Jan of each year) by BU
PIDX = {(2024, 1): 1.0, (2024, 2): 1.0, (2024, 3): 1.0,
        (2025, 1): 1.035, (2025, 2): 1.03, (2025, 3): 1.035,
        (2026, 1): 1.035 * 1.07, (2026, 2): 1.03 * 1.04, (2026, 3): 1.035 * 1.05}


def mix_weight(r, y, country):
    w = r.W
    if y == 2026 and r.Category == "PPE consumables": w *= 1.9          # mix shift to low-margin PPE
    if y == 2026 and r.Category in ("Control valves", "Gas detection"): w *= .7
    if country == "Brazil" and y >= 2025 and r.Category in ("Centrifugal pumps", "Submersible pumps"): w *= .75
    return w


DISC = {"Enterprise": (.06, .12), "Mid-market": (.02, .07), "Small": (0, .03)}

cust = cust.rename(columns={"CustomerKey": "CK"})
inv = inv.merge(cust[["CK", "Segment", "Country"]], left_on="CustomerKey", right_on="CK")
lines = []
for r in inv.itertuples():
    y, bu, A = r.InvoiceDate.year, r.BusinessUnitKey, round(r.Amount, 2)
    pb = prod[prod.BusinessUnitKey == bu]
    w = np.array([mix_weight(p, y, r.Country) for p in pb.itertuples()])
    n = int(rng.integers(1, {1: 6, 2: 9, 3: 3}[bu] + 1))
    picks = rng.choice(pb.index, size=min(n, len(pb)), replace=False, p=w / w.sum())
    d0, d1_ = DISC[r.Segment]
    used, ln = 0.0, 0
    order = list(picks) + list(rng.choice(pb.index, size=4, p=w / w.sum()))  # extra candidates to fill the invoice
    shares = list(rng.dirichlet(np.ones(len(picks)) * 1.5) * .95) + [1.0] * 4
    seen = set()
    for ix, s_ in zip(order, shares):
        p = prod.loc[ix]
        if p.ProductCode == FILLER[bu] or ix in seen: continue
        rem = A * .97 - used
        lp = round(p.ListPrice2024 * PIDX[(y, bu)] * (1 + rng.normal(0, .01)), 2)
        net_unit = lp * (1 - rng.uniform(d0, d1_))
        if net_unit > rem: continue
        q = int(min(s_ * A, rem) // net_unit)
        if q < 1: continue
        seen.add(ix)
        amt = round(q * net_unit, 2)
        ln += 1
        used += amt
        lines.append((r.InvoiceID, ln, r.InvoiceDate.date(), int(r.CustomerKey), p.ProductKey, q, lp, amt))
        if used >= A * .93: break
    # filler line closes the invoice exactly
    p = prod[prod.ProductCode == FILLER[bu]].iloc[0]
    lp = round(p.ListPrice2024 * PIDX[(y, bu)], 2)
    R = round(A - used, 2)
    disc = rng.uniform(d0, d1_)
    q = max(1, int(round(R / (lp * (1 - disc)))))
    while R > q * lp:
        q += 1
    ln += 1
    lines.append((r.InvoiceID, ln, r.InvoiceDate.date(), int(r.CustomerKey), p.ProductKey, q, lp, R))

L = pd.DataFrame(lines, columns=["InvoiceID", "LineNo", "InvoiceDate", "CustomerKey", "ProductKey", "Quantity",
                                 "UnitListPrice", "NetAmount"])
L = L.merge(inv[["InvoiceID", "RegionKey", "BusinessUnitKey"]], on="InvoiceID")
L = L.merge(prod[["ProductKey", "ListPrice2024", "CostRatio"]], on="ProductKey")
# standard cost: 2024 list x cost ratio, +9% input-cost spike on pumps & valves from Jul-2025 (dashboard 1 story)
spike = np.where((L.BusinessUnitKey == 1) & (pd.to_datetime(L.InvoiceDate) >= "2025-07-01"), 1.09, 1.0)
L["CostAmount"] = L.Quantity * L.ListPrice2024 * L.CostRatio * spike
# scale to dashboard 1 COGS by month x country x BU
cogs_acc = acc[acc.PLSection == "Cost of Goods Sold"].AccountKey
cg = ff[(ff.ScenarioKey == 1) & ff.AccountKey.isin(cogs_acc)].groupby(["Date", "RegionKey", "BusinessUnitKey"]).Amount.sum().mul(-1)
L["Month"] = pd.to_datetime(L.InvoiceDate).dt.to_period("M").dt.to_timestamp()
cur = L.groupby(["Month", "RegionKey", "BusinessUnitKey"]).CostAmount.sum()
fac = (cg.rename_axis(["Month", "RegionKey", "BusinessUnitKey"]) / cur).rename("f")
L = L.merge(fac.reset_index(), on=["Month", "RegionKey", "BusinessUnitKey"], how="left")
print("cost scale factor", fac.describe().round(3).to_dict())
L["CostAmount"] = (L.CostAmount * L.f).round(2)
L["GrossAmount"] = (L.Quantity * L.UnitListPrice).round(2)
L = L.sort_values(["InvoiceDate", "InvoiceID", "LineNo"]).reset_index(drop=True)

# ---------------- customers with history (SCD2 source) ----------------
AM = {"Argentina": ["Sofía Paredes", "Tomás Herrera"], "Chile": ["Ignacio Rojas", "Valentina Soto"],
      "Brazil": ["Rafael Costa", "Juliana Alves"], "Mexico": ["Diego Navarro", "Mariana Cruz"]}
NEW_AM = {"Brazil": "Bruno Lima", "Mexico": "Andrea Salinas"}
cust["CustomerCode"] = [f"C{k:04d}" for k in cust.CK]
chg = []
for c in cust.itertuples():
    am = AM[c.Country][int(rng.integers(0, 2))]
    seg, terms = c.Segment, int(c.PaymentTerms)
    chg.append((c.CustomerCode, date(2023, 1, 1), am, seg, terms))
    if c.Country in NEW_AM and rng.random() < .45:           # Jul-2025 regional reorganization
        am = NEW_AM[c.Country]
        chg.append((c.CustomerCode, date(2025, 7, 1), am, seg, terms))
    if seg == "Mid-market" and rng.random() < .12:             # upgraded to Enterprise in 2026
        seg = "Enterprise"
        chg.append((c.CustomerCode, date(2026, 1, 1), am, seg, terms))
    elif rng.random() < .05:                                   # payment terms renegotiated
        terms = 60 if terms < 60 else 45
        chg.append((c.CustomerCode, date(2026, 1, 1), am, seg, terms))
CH = pd.DataFrame(chg, columns=["CustomerCode", "EffectiveDate", "AccountManager", "Segment", "PaymentTerms"])
CU = cust[["CustomerCode", "CustomerName", "Country"]]

# ---------------- plan (budget + forecast) from dashboard 1 ----------------
rev_acc = acc[acc.IsRevenue == 1].AccountKey
pl = ff[ff.ScenarioKey.isin([2, 3])].copy()
pl["Kind"] = np.where(pl.AccountKey.isin(rev_acc), "Revenue", np.where(pl.AccountKey.isin(cogs_acc), "COGS", None))
pl = pl[pl.Kind.notna()]
plan = pl.pivot_table(index=["ScenarioKey", "Date", "RegionKey", "BusinessUnitKey"], columns="Kind", values="Amount",
                      aggfunc="sum").reset_index()
plan["COGS"] = -plan.COGS
plan["Scenario"] = plan.ScenarioKey.map({2: "Budget", 3: "Forecast"})
plan = plan.rename(columns={"Date": "MonthStart"})[["Scenario", "MonthStart", "RegionKey", "BusinessUnitKey", "Revenue", "COGS"]]
plan[["Revenue", "COGS"]] = plan[["Revenue", "COGS"]].round(2)

# ---------------- staging extract with injected data-quality problems ----------------
S = L.merge(CU[["CustomerCode"]].assign(CustomerKey=cust.CK.values), on="CustomerKey") \
     .merge(prod[["ProductKey", "ProductCode"]], on="ProductKey")
S = S[["InvoiceID", "LineNo", "InvoiceDate", "CustomerCode", "ProductCode", "RegionKey", "BusinessUnitKey",
       "Quantity", "UnitListPrice", "NetAmount", "CostAmount"]].copy()
S["InvoiceDate"] = S.InvoiceDate.astype(str)
bad = []
dup = S.sample(25, random_state=1)
bad.append(dup)                                                         # exact duplicates
b = S.sample(8, random_state=2).copy(); b["ProductCode"] = ["PV-999", "SE-000", "XX-1", "PV-1O1", "", "SE-2O1", "FS-999", "N/A"]; b["LineNo"] += 100; bad.append(b)
b = S.sample(6, random_state=3).copy(); b["InvoiceDate"] = None; b["LineNo"] += 200; bad.append(b)
b = S.sample(10, random_state=4).copy(); b["Quantity"] = [0, -1, -2, 0, -5, 0, -1, -3, 0, -10]; b["LineNo"] += 300; bad.append(b)
b = S.sample(5, random_state=5).copy(); b["CustomerCode"] = ["C9999", "C0000", "", "C12O", "TEST"]; b["LineNo"] += 400; bad.append(b)
STG = pd.concat([S] + bad).sample(frac=1, random_state=9).reset_index(drop=True)

# ---------------- write ----------------
prod_out = prod[["ProductKey", "ProductCode", "ProductName", "Category", "BusinessUnitKey", "UnitOfMeasure", "ListPrice2024"]]
prod_out.to_csv(f"{OUT}/products.csv", index=False)
CU.to_csv(f"{OUT}/customers.csv", index=False)
CH.to_csv(f"{OUT}/customer_changes.csv", index=False)
STG.to_csv(f"{OUT}/sales_lines_extract.csv", index=False)
plan.to_csv(f"{OUT}/sales_plan.csv", index=False)

# ---------------- checks ----------------
print("lines", len(L), "staging rows", len(STG), "injected bad", len(STG) - len(S))
tot = L.groupby(pd.to_datetime(L.InvoiceDate).dt.year)[["NetAmount", "CostAmount", "GrossAmount"]].sum().round(0)
print(tot)
inv_check = (L.groupby("InvoiceID").NetAmount.sum() - inv.set_index("InvoiceID").Amount).abs().max()
print("max invoice diff", round(inv_check, 4))
L["Year"] = pd.to_datetime(L.InvoiceDate).dt.year
L["M"] = pd.to_datetime(L.InvoiceDate).dt.month
ytd = L[L.M <= 11]
g = ytd.groupby(["Year"]).agg(Net=("NetAmount", "sum"), Cost=("CostAmount", "sum"), Q=("Quantity", "sum"))
g["GM%"] = 1 - g.Cost / g.Net
print(g.round(3))
# simple PVM 2026 vs 2025 YTD
a = ytd.groupby(["ProductKey", "Year"]).agg(R=("NetAmount", "sum"), Q=("Quantity", "sum")).unstack("Year")
cy, py = a.xs(2026, level=1, axis=1), a.xs(2025, level=1, axis=1)
both = (cy.Q > 0) & (py.Q > 0)
price = (cy.Q * (cy.R / cy.Q - py.R / py.Q))[both].sum()
vm = ((cy.Q - py.Q) * py.R / py.Q)[both].sum()
vol = py.R[both].sum() * (cy.Q[both].sum() / py.Q[both].sum() - 1)
print("dRev", round(cy.R.sum() - py.R.sum()), "price", round(price), "volume", round(vol), "mix", round(vm - vol))
cat = ytd.merge(prod[["ProductKey", "Category"]]).groupby(["Category", "Year"]).NetAmount.sum().unstack().round(0)
print(cat)
print("SCD2 versions", len(CH), CH.groupby("EffectiveDate").size().to_dict())
