"""Synthetic AR & cash data for Andes Industrial Supply (dashboard 2).

Billing ties to dashboard 1: monthly invoiced amount per country x business unit
equals actual net revenue in 01-pnl-variance/data/FactFinancials.csv.
Embedded stories:
  * Brazil customers pay ~25 days late on average
  * Invoices issued Jun-Sep 2026 are paid ~12 days later (DSO spike in Q3 2026)
  * Grupo Petrolero Huasteca (Mexico) has disputed May-Jul 2026 invoices > 90 days
  * 13-week cash forecast dips below the 2.5M minimum in late Dec / Jan
    (year-end bonus + annual income tax + holiday collections slowdown)
"""
import sys
import numpy as np
import pandas as pd
from datetime import date, timedelta

P1 = sys.argv[1]   # dashboard 1 data folder
OUT = sys.argv[2]  # output data folder
rng = np.random.default_rng(42)
ASOF = date(2026, 11, 30)

# ---------------- revenue to invoice ----------------
ff = pd.read_csv(f"{P1}/FactFinancials.csv", parse_dates=["Date"])
acc = pd.read_csv(f"{P1}/DimAccount.csv")
reg = pd.read_csv(f"{P1}/DimRegion.csv")
bu = pd.read_csv(f"{P1}/DimBusinessUnit.csv")
rev = ff[ff.AccountKey.isin(acc[acc.IsRevenue == 1].AccountKey)]
act = rev[rev.ScenarioKey == 1].groupby(["Date", "RegionKey", "BusinessUnitKey"]).Amount.sum().reset_index()
fc = rev[(rev.ScenarioKey == 3) & (rev.Date == "2026-12-01")].Amount.sum()

# ---------------- customers ----------------
pre = {1: ["Metalúrgica", "Petroquímica", "Minera", "Agroindustrias", "Frigorífico", "Siderúrgica", "Química",
           "Papelera", "Energía", "Construcciones"],
       2: ["Minera", "Celulosa", "Pesquera", "Energía", "Constructora", "Viña Industrial", "Química", "Puerto",
           "Sanitaria", "Fundición"],
       3: ["Mineração", "Petroquímica", "Siderúrgica", "Agroindústria", "Celulose", "Energia", "Química",
           "Metalúrgica", "Construtora", "Saneamento"],
       4: ["Grupo Minero", "Petroquímica", "Cementos", "Aceros", "Energía", "Química", "Agroindustrial",
           "Automotriz", "Constructora", "Embotelladora"]}
suf = {1: ["del Sur", "Pampeana", "Andina", "Patagónica", "del Litoral", "Cuyana", "del Plata", "Norteña",
           "Austral", "Serrana"],
       2: ["Atacama", "del Pacífico", "Austral", "Los Andes", "Biobío", "Cordillera", "Valle Central",
           "del Norte", "Magallanes", "Maule"],
       3: ["Paulista", "do Vale", "Atlântica", "Mineira", "do Sul", "Cerrado", "Gaúcha", "Bahiana",
           "Amazônia", "Paranaense"],
       4: ["del Bajío", "Norteña", "Sierra Madre", "del Golfo", "Azteca", "Occidente", "Sonora",
           "Monterrey", "Potosina", "Yucatán"]}
legal = {1: "S.A.", 2: "SpA", 3: "Ltda.", 4: "S.A. de C.V."}
ncust = {1: 34, 2: 26, 3: 30, 4: 30}
rows, used = [], set()
k = 0
for rk in [1, 2, 3, 4]:
    for _ in range(ncust[rk]):
        while True:
            nm = f"{rng.choice(pre[rk])} {rng.choice(suf[rk])}"
            if nm not in used:
                used.add(nm)
                break
        k += 1
        seg = rng.choice(["Enterprise", "Mid-market", "Small"], p=[.2, .45, .35])
        terms = int(rng.choice([30, 45, 60], p=[.6, .3, .1] if seg != "Enterprise" else [.3, .4, .3]))
        late = max(-4, rng.normal(1, 5)) + (18 if rk == 3 else 0) + (3 if seg == "Small" else 0)
        w = rng.lognormal(0, 1.1) * {"Enterprise": 4, "Mid-market": 1.6, "Small": .6}[seg]
        aff = rng.dirichlet([1.2, 1.2, 1.2])
        rows.append(dict(CustomerKey=k, CustomerName=f"{nm} {legal[rk]}", RegionKey=rk, Segment=seg,
                         PaymentTerms=terms, base_late=late, w=w, a1=aff[0], a2=aff[1], a3=aff[2]))
cust = pd.DataFrame(rows)
# key customer with the disputed invoices
hk = cust[cust.RegionKey == 4].sort_values("w").index[-1]
cust.loc[hk, ["CustomerName", "Segment", "PaymentTerms", "base_late", "w"]] = \
    ["Grupo Petrolero Huasteca S.A. de C.V.", "Enterprise", 60, 6, cust.loc[hk, "w"] * 1.6]
HUASTECA = int(cust.loc[hk, "CustomerKey"])

# ---------------- invoices ----------------
inv = []
for _, r in act.iterrows():
    d0 = r.Date.date()
    ndays = (pd.Timestamp(d0) + pd.offsets.MonthEnd(0)).day
    c = cust[cust.RegionKey == r.RegionKey]
    wt = (c.w * c[f"a{r.BusinessUnitKey}"]).values
    n = max(3, int(round(r.Amount / 24000 * rng.uniform(.8, 1.2))))
    pick = rng.choice(c.index, size=n, p=wt / wt.sum())
    amt = rng.lognormal(0, .6, n)
    amt = amt / amt.sum() * r.Amount
    for ci, a in zip(pick, amt):
        day = int(rng.integers(1, ndays + 1))
        inv.append(dict(CustomerKey=int(cust.CustomerKey[ci]), RegionKey=int(r.RegionKey),
                        BusinessUnitKey=int(r.BusinessUnitKey), InvoiceDate=date(d0.year, d0.month, day),
                        Amount=round(a, 2)))
inv = pd.DataFrame(inv)
# make sure the last day of data has an invoice
inv.loc[inv[inv.InvoiceDate >= date(2026, 11, 1)].index[0], "InvoiceDate"] = ASOF
# round amounts to cents while keeping the monthly totals intact
inv = inv.sort_values(["InvoiceDate", "CustomerKey"]).reset_index(drop=True)
inv["InvoiceID"] = [f"INV-{d.year}-{i:05d}" for i, d in enumerate(inv.InvoiceDate, 1)]
inv = inv.merge(cust[["CustomerKey", "PaymentTerms", "base_late"]], on="CustomerKey")
inv["DueDate"] = [d + timedelta(days=int(t)) for d, t in zip(inv.InvoiceDate, inv.PaymentTerms)]

late = inv.base_late + rng.normal(0, 5, len(inv))
q3 = inv.InvoiceDate.between(date(2026, 6, 1), date(2026, 9, 30))
late[q3] += 12 + rng.normal(0, 4, q3.sum())
disp = (inv.CustomerKey == HUASTECA) & inv.InvoiceDate.between(date(2026, 5, 1), date(2026, 7, 10))
paid = [d + timedelta(days=int(round(l))) for d, l in zip(inv.DueDate, late)]
paid = [max(p, i + timedelta(days=3)) for p, i in zip(paid, inv.InvoiceDate)]
inv["PaidDate"] = paid
inv.loc[disp, "PaidDate"] = None                       # disputed, still open
bad = rng.random(len(inv)) < np.where(inv.base_late > 20, .012, .002)
inv.loc[bad & (inv.InvoiceDate < date(2026, 3, 1)), "PaidDate"] = None  # a few written-off-style leftovers
inv.loc[inv.PaidDate.notna() & (inv.PaidDate > ASOF), "PaidDate"] = None
inv["late"] = late

cols = ["InvoiceID", "CustomerKey", "RegionKey", "BusinessUnitKey", "InvoiceDate", "DueDate", "PaidDate", "Amount"]
inv[cols].to_csv(f"{OUT}/FactInvoices.csv", index=False)

# customer attributes
bill = inv.groupby("CustomerKey").Amount.sum() / 35
cust["CreditLimit"] = (np.ceil(bill.reindex(cust.CustomerKey).fillna(20000).values * 4.0 / 25000) * 25000).astype(int)
cust.loc[hk, "CreditLimit"] = int(np.ceil(bill[HUASTECA] * 1.5 / 25000) * 25000)
cust["RiskRating"] = pd.cut(cust.base_late, [-99, 5, 12, 22, 999], labels=["A", "B", "C", "D"]).astype(str)
cust.loc[hk, "RiskRating"] = "C"
cust = cust.merge(reg[["RegionKey", "Country"]], on="RegionKey")
cust[["CustomerKey", "CustomerName", "Country", "Segment", "PaymentTerms", "CreditLimit", "RiskRating"]] \
    .to_csv(f"{OUT}/DimCustomer.csv", index=False)

pd.DataFrame({"BucketKey": [1, 2, 3, 4, 5], "Bucket": ["Current", "1-30", "31-60", "61-90", "90+"],
              "MinDays": [-9999, 1, 31, 61, 91], "MaxDays": [0, 30, 60, 90, 99999], "BucketSort": [1, 2, 3, 4, 5]}) \
    .to_csv(f"{OUT}/DimAgingBucket.csv", index=False)
reg.to_csv(f"{OUT}/DimRegion.csv", index=False)
bu.to_csv(f"{OUT}/DimBusinessUnit.csv", index=False)

# ---------------- 13-week cash: 13 actual + 13 forecast ----------------
W0 = date(2026, 8, 31)
weeks = [W0 + timedelta(weeks=i) for i in range(26)]
dw = pd.DataFrame({"WeekNum": range(-12, 14), "WeekStart": weeks})
dw["Scenario"] = np.where(dw.WeekNum <= 0, "Actual", "Forecast")
dw["WeekLabel"] = [d.strftime("%b %d").replace(" 0", " ") for d in weeks]
dw.to_csv(f"{OUT}/DimWeek.csv", index=False)

cats = pd.DataFrame({"CategoryKey": range(1, 8),
                     "Category": ["Customer collections", "Other inflows", "Suppliers", "Payroll & bonus",
                                  "Taxes", "Capex", "Debt service"],
                     "Direction": ["Inflow", "Inflow"] + ["Outflow"] * 5, "CategorySort": range(1, 8)})
cats.to_csv(f"{OUT}/DimCashCategory.csv", index=False)


def wk(d):
    i = (d - W0).days // 7
    return i - 12 if 0 <= i < 26 else None


coll = np.zeros(26)
# actual collections = invoice payments
for d, a in zip(inv.PaidDate, inv.Amount):
    if d is not None and not pd.isna(d) and d < ASOF:
        i = wk(d)
        if i is not None: coll[i + 12] += a
# forecast: open AR at as-of collected at expected date
openinv = inv[inv.PaidDate.isna() & ~disp]
for _, r in openinv.iterrows():
    exp = r.DueDate + timedelta(days=int(max(3, r.base_late)))
    if exp < ASOF: exp = ASOF + timedelta(days=int(rng.integers(7, 50)))
    if date(2026, 12, 20) <= exp <= date(2027, 1, 6) and rng.random() < .6: exp += timedelta(days=8)  # holiday slowdown
    i = wk(exp)
    if i is not None and i >= 1: coll[i + 12] += r.Amount
# new billing Dec-Feb (Dec forecast from dashboard 1; Jan/Feb seasonally lower), avg 50 days to collect
for m, tot in [(date(2026, 12, 1), fc), (date(2027, 1, 1), fc * .88), (date(2027, 2, 1), fc * .92)]:
    for _ in range(120):
        d = m + timedelta(days=int(rng.integers(0, 28)) + int(rng.normal(50, 12)))
        if date(2026, 12, 20) <= d <= date(2027, 1, 6) and rng.random() < .6: d += timedelta(days=8)
        i = wk(d)
        if i is not None and i >= 1: coll[i + 12] += tot / 120

cash = []
for i, ws in enumerate(weeks):
    n = i - 12
    base_out = 3.0e6 / 4.33
    v = {1: coll[i],
         2: 25000 + rng.normal(0, 8000),
         3: -(base_out * .55 * rng.uniform(.85, 1.15)) - (450000 if ws == date(2026, 12, 21) else 0),
         4: -(430000 if i % 2 == 0 else 60000) - (1450000 if ws == date(2026, 12, 14) else 0),
         5: -(330000 if any((ws + timedelta(days=x)).day == 18 for x in range(7)) else 30000)
            - (1600000 if ws == date(2027, 1, 11) else 0),
         6: -(220000 if n in (-9, -4, 2, 7, 11) else 0),
         7: -(160000 if ws.day <= 7 else 0)}
    for ck, a in v.items():
        cash.append(dict(WeekNum=n, CategoryKey=ck, Amount=round(float(a), 2)))
cash = pd.DataFrame(cash)
cash.to_csv(f"{OUT}/FactCash.csv", index=False)

# ---------------- report ----------------
OPEN = 3400000
net = cash.groupby("WeekNum").Amount.sum()
bal = OPEN + net.cumsum()
print(pd.DataFrame({"label": dw.WeekLabel.values, "coll": coll.round(), "net": net.values.round(),
                    "bal": bal.values.round()}).to_string())
print("invoices", len(inv), "customers", len(cust))
o = inv[inv.PaidDate.isna()].copy()
o["dpd"] = [(ASOF - d).days for d in o.DueDate]
print("AR", o.Amount.sum().round(), "pastdue", o[o.dpd > 0].Amount.sum().round(), ">90", o[o.dpd > 90].Amount.sum().round())
print("Huasteca open", o[o.CustomerKey == HUASTECA].Amount.sum().round())
l90 = inv[(inv.InvoiceDate > ASOF - timedelta(days=90))].Amount.sum()
print("DSO", round(o.Amount.sum() / l90 * 90, 1))
