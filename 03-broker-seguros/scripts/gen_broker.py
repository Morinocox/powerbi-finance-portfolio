"""Datos sintéticos de un broker de seguros (Argentina, ARS). Fecha de corte: 30/11/2026.

Historias incluidas:
  * La renovación de Automotor cae en 2026 (de ~88% a ~75%), con "Precio" como motivo principal
  * Los clientes que pagan con cupón/efectivo concentran la morosidad y las anulaciones por falta de pago
  * Brújula Seguros tiene una siniestralidad de Automotor muy por encima del resto
  * Faro Seguros liquida comisiones a ~90 días (el resto a ~30)
  * Una productora (Lucía Fernández) concentra la cartera; Javier Molina tiene la renovación más baja
"""
import sys
import numpy as np
import pandas as pd
from datetime import date, timedelta

OUT = sys.argv[1]
rng = np.random.default_rng(7)
ASOF = date(2026, 11, 30)
START = date(2023, 1, 1)


def add_months(d, m):
    y, mo = divmod(d.month - 1 + m, 12)
    y += d.year
    mo += 1
    import calendar
    return date(y, mo, min(d.day, calendar.monthrange(y, mo)[1]))


# price index (monthly inflation)
def g(d):
    if d.year == 2023: return .07
    if d.year == 2024: return .06 if d.month <= 4 else .035
    if d.year == 2025: return .022
    return .019


IDX = {}
v = 1.0
d = date(2023, 1, 1)
while d <= date(2027, 12, 1):
    IDX[(d.year, d.month)] = v
    v *= 1 + g(d)
    d = add_months(d, 1)
base_ref = IDX[(2024, 1)]
def idx(d): return IDX[(d.year, d.month)] / base_ref


# ---------------- dimensions ----------------
RAMOS = pd.DataFrame([
    # key, ramo, term, base premium (annual, ARS Jan-24), commission, claim freq/yr, severity (x annual prem), renew, mix
    (1, "Automotor", 6, 700_000, .17, .14, 3.3, .88, .45),
    (2, "Hogar", 12, 150_000, .25, .05, 3.0, .91, .20),
    (3, "Vida", 12, 120_000, .20, .006, 30, .93, .08),
    (4, "Accidentes Personales", 12, 60_000, .25, .02, 8, .86, .08),
    (5, "Integral de Comercio", 12, 600_000, .20, .07, 2.8, .89, .10),
    (6, "Caución", 12, 300_000, .25, .01, 12, .82, .04),
    (7, "ART", 12, 1_600_000, .06, .20, 2.4, .90, .05),
], columns=["RamoKey", "Ramo", "Vigencia", "Prima", "Com", "Freq", "Sev", "Renov", "Mix"])
RAMOS["RamoOrden"] = RAMOS.RamoKey

ASEG = pd.DataFrame([
    (1, "Cóndor Seguros", 1.00, 30, .32),
    (2, "Horizonte Seguros", 1.00, 30, .24),
    (3, "Brújula Seguros", 1.00, 35, .18),
    (4, "Faro Seguros", 1.00, 90, .14),
    (5, "Ceibo Seguros", 1.00, 30, .12),
], columns=["AseguradoraKey", "Aseguradora", "f", "Liq", "Share"])

PROD = pd.DataFrame([
    (1, "Lucía Fernández", .34, 1.02), (2, "Martín Gómez", .20, 1.00), (3, "Carolina Ruiz", .16, 1.01),
    (4, "Diego Sosa", .12, .99), (5, "Valeria Paz", .10, 1.00), (6, "Javier Molina", .08, .90),
], columns=["ProductorKey", "Productor", "Share", "RenovF"])

nombres = ["María", "Juan", "Laura", "Carlos", "Ana", "Pablo", "Sofía", "Andrés", "Paula", "Gustavo", "Julieta",
           "Fernando", "Natalia", "Sergio", "Florencia", "Ricardo", "Camila", "Hernán", "Gabriela", "Marcelo",
           "Silvina", "Federico", "Romina", "Leandro", "Mariana", "Alejandro", "Cecilia", "Nicolás", "Verónica",
           "Ezequiel", "Lorena", "Matías", "Daniela", "Facundo", "Agustina", "Roberto", "Analía", "Gonzalo"]
apellidos = ["González", "Rodríguez", "López", "Martínez", "García", "Pérez", "Romero", "Díaz", "Álvarez",
             "Torres", "Ruiz", "Ramírez", "Flores", "Benítez", "Acosta", "Medina", "Herrera", "Suárez", "Aguirre",
             "Giménez", "Gutiérrez", "Pereyra", "Rojas", "Molina", "Castro", "Ortiz", "Silva", "Núñez", "Luna",
             "Juárez", "Cabrera", "Ríos", "Ferreyra", "Godoy", "Morales", "Domínguez", "Moreno", "Peralta",
             "Vega", "Carrizo", "Quiroga", "Ponce", "Ledesma", "Vázquez", "Sánchez", "Méndez"]
emp_a = ["Transportes", "Distribuidora", "Ferretería", "Panadería", "Estudio", "Talleres", "Logística",
         "Metalúrgica", "Constructora", "Farmacia", "Almacén", "Textil", "Librería", "Gastronomía", "Agro"]
emp_b = ["del Oeste", "San Martín", "Los Álamos", "Belgrano", "La Esquina", "del Sur", "Las Heras", "El Puente",
         "Rivadavia", "Del Valle", "Norte", "Mitre", "La Ribera", "San José", "Palermo", "Del Parque"]
ZONAS = ["CABA", "GBA Norte", "GBA Oeste", "GBA Sur", "Interior"]

NCLI = 2100
cli, used = [], set()
for k in range(1, NCLI + 1):
    emp = rng.random() < .15
    while True:
        if emp:
            nm = f"{rng.choice(emp_a)} {rng.choice(emp_b)} {rng.choice(['S.R.L.', 'S.A.', 'S.A.S.'])}"
        else:
            nm = f"{rng.choice(apellidos)}, {rng.choice(nombres)}" + (f" {rng.choice(nombres)}" if rng.random() < .5 else "")
        if nm not in used:
            used.add(nm); break
    fp = rng.choice(["Débito automático", "Tarjeta de crédito", "Cupón / efectivo"], p=[.52, .28, .20])
    cli.append(dict(ClienteKey=k, Cliente=nm, TipoCliente="Empresa" if emp else "Persona",
                    Zona=rng.choice(ZONAS, p=[.33, .25, .15, .15, .12]), FormaPago=fp,
                    ProductorKey=int(rng.choice(PROD.ProductorKey, p=PROD.Share))))
CLI = pd.DataFrame(cli)

PAY = {"Débito automático": (0, 0, .008), "Tarjeta de crédito": (0, 4, .02), "Cupón / efectivo": (2, 28, .09)}
RENOV_F = {"Débito automático": 1.02, "Tarjeta de crédito": 1.0, "Cupón / efectivo": .93}

# ---------------- policies (simulated line by line) ----------------
pol, cuo, sin = [], [], []
pid = 0
cid = 0
sid = 0


def pick_ramo(emp):
    if emp:
        p = np.array([.34, 0, .06, .06, .32, .14, .08])
    else:
        p = np.array([.52, .25, .10, .10, .03, 0, 0])
    return int(rng.choice(RAMOS.RamoKey, p=p / p.sum()))


def renew_prob(r, d, prod, fp):
    p = RAMOS.Renov[r - 1]
    if r == 1 and d >= date(2026, 3, 1): p = .74          # auto price war in 2026
    elif r == 1 and d >= date(2025, 11, 1): p = .82
    return min(.99, p * PROD.RenovF[prod - 1] * RENOV_F[fp])


lines = []
for _, c in CLI.iterrows():
    n = 1 + rng.poisson(.45 if c.TipoCliente == "Persona" else 1.0)
    for _ in range(n):
        # initial book (2023) or new business later, growing
        if rng.random() < .45:
            s = START + timedelta(days=int(rng.integers(0, 364)))
        else:
            s = date(2024, 1, 1) + timedelta(days=int(rng.beta(1.3, 1.0) * (ASOF - date(2024, 1, 1)).days))
        lines.append((c, pick_ramo(c.TipoCliente == "Empresa"), s))

for c, r, s in lines:
    R = RAMOS.iloc[r - 1]
    aseg = int(rng.choice(ASEG.AseguradoraKey, p=ASEG.Share))
    cfac = rng.lognormal(0, .35) * (2.5 if c.TipoCliente == "Empresa" and r in (5, 7) else 1)
    contado = rng.random() < (.08 if r == 1 else .22)
    prev = None
    while s <= ASOF:
        pid += 1
        term = int(R.Vigencia)
        e = add_months(s, term)
        annual = R.Prima * idx(s) * cfac
        prem = annual * term / 12
        com = R.Com
        baja, motivo, ren = None, None, None
        # installments
        n_c = 1 if contado else term
        unpaid_run = 0
        d0, d1, pu = PAY[c.FormaPago]
        for k in range(n_c):
            due = add_months(s, k)
            if baja and due > baja: break
            cid += 1
            amt = prem / n_c
            never = rng.random() < pu
            if never:
                unpaid_run += 1
                paid = None
            else:
                unpaid_run = 0
                late = int(rng.integers(d0, d1 + 1)) + (int(rng.integers(5, 30)) if rng.random() < pu * 2 else 0)
                paid = due + timedelta(days=late)
            liq = None
            if paid:
                L = int(ASEG.Liq[aseg - 1])
                liq = date(paid.year, paid.month, 1) + timedelta(days=32)
                liq = date(liq.year, liq.month, 10) + timedelta(days=L - 30 + int(rng.integers(-5, 6)))
            cuo.append(dict(CuotaID=cid, PolizaID=f"POL-{pid:06d}", ClienteKey=int(c.ClienteKey), RamoKey=r,
                            AseguradoraKey=aseg, ProductorKey=int(c.ProductorKey), NroCuota=k + 1, Vencimiento=due,
                            FechaPago=paid, Monto=round(amt, 2), Comision=round(amt * com, 2), FechaLiquidacion=liq))
            if unpaid_run >= 2 and baja is None:
                baja, motivo = due + timedelta(days=30), "Falta de pago"
        # other mid-term cancellations
        if baja is None and rng.random() < .02 * term / 12:
            baja = s + timedelta(days=int(rng.integers(20, term * 30 - 10)))
            motivo = rng.choice(["Venta del bien", "Cierre del negocio", "Otro"], p=[.6, .2, .2]) \
                if r in (1, 5, 7) else "Otro"
        # claims
        lam = R.Freq * term / 12 * (1.3 if (aseg == 3 and r == 1) else 1)
        end_active = min(e, baja or e, ASOF)
        for _ in range(rng.poisson(lam)):
            if end_active <= s: break
            fd = s + timedelta(days=int(rng.integers(0, max(1, (end_active - s).days))))
            sev = R.Sev * (1.15 if (aseg == 3 and r == 1) else 1)
            amt = annual * sev * rng.lognormal(-.32, .8)
            age = (ASOF - fd).days
            if age < 45 or rng.random() < .08:
                est, fpg = "En trámite", None
            elif rng.random() < .13:
                est, fpg = "Rechazado", None
            else:
                est, fpg = "Pagado", fd + timedelta(days=int(rng.integers(20, 75)))
                if fpg > ASOF: est, fpg = "En trámite", None
            sid += 1
            sin.append(dict(SiniestroID=f"SIN-{sid:05d}", PolizaID=f"POL-{pid:06d}", ClienteKey=int(c.ClienteKey),
                            RamoKey=r, AseguradoraKey=aseg, ProductorKey=int(c.ProductorKey), FechaSiniestro=fd,
                            Estado=est, FechaPago=fpg, Monto=round(amt, 2)))
        # renewal decision
        if baja is None and e <= ASOF:
            ren = int(rng.random() < renew_prob(r, e, int(c.ProductorKey), c.FormaPago))
            if not ren:
                if r == 1 and e >= date(2026, 3, 1):
                    motivo = rng.choice(["Precio", "Se fue a la competencia", "Venta del bien", "Otro"], p=[.62, .2, .12, .06])
                else:
                    motivo = rng.choice(["Precio", "Se fue a la competencia", "Venta del bien", "Otro"], p=[.35, .25, .25, .15])
        if baja and baja > ASOF:  # announced in the future: still active at cut-off
            baja, motivo = None, None
        estado = "Anulada" if baja else ("Vigente" if e > ASOF else ("Renovada" if ren else "No renovada"))
        pol.append(dict(PolizaID=f"POL-{pid:06d}", ClienteKey=int(c.ClienteKey), RamoKey=r, AseguradoraKey=aseg,
                        ProductorKey=int(c.ProductorKey), FechaInicio=s, FechaFin=e, FechaBaja=baja,
                        PrimaPoliza=round(prem, 2), PrimaAnual=round(annual, 2), ComisionPct=com,
                        Renovada=ren, MotivoBaja=motivo, Estado=estado, EsRenovacion=int(prev is not None)))
        if baja or (ren == 0) or e > ASOF: break
        prev = pid
        if rng.random() < .07:  # renewed with another insurer through the broker
            aseg = int(rng.choice(ASEG.AseguradoraKey, p=ASEG.Share))
        s = e

P = pd.DataFrame(pol); C = pd.DataFrame(cuo); S = pd.DataFrame(sin)
# cut everything at the cut-off date
C.loc[C.FechaPago.notna() & (C.FechaPago > ASOF), "FechaPago"] = None
C.loc[C.FechaLiquidacion.notna() & ((C.FechaLiquidacion > ASOF) | C.FechaPago.isna()), "FechaLiquidacion"] = None
C = C[C.Vencimiento <= date(2027, 6, 30)]

P["FechaSalida"] = [b if b is not None and not pd.isna(b) else (f if r == 0 else None)
                    for b, f, r in zip(P.FechaBaja, P.FechaFin, P.Renovada)]
C = C.merge(P[["PolizaID", "FechaBaja"]].rename(columns={"FechaBaja": "FechaBajaPoliza"}), on="PolizaID", how="left")
P["Renovada"] = P.Renovada.astype("Int64")
P.to_csv(f"{OUT}/FactPolizas.csv", index=False)
C.to_csv(f"{OUT}/FactCuotas.csv", index=False)
S.to_csv(f"{OUT}/FactSiniestros.csv", index=False)
CLI.drop(columns=["ProductorKey"]).to_csv(f"{OUT}/DimCliente.csv", index=False)
RAMOS[["RamoKey", "Ramo", "RamoOrden"]].to_csv(f"{OUT}/DimRamo.csv", index=False)
ASEG[["AseguradoraKey", "Aseguradora"]].to_csv(f"{OUT}/DimAseguradora.csv", index=False)
PROD[["ProductorKey", "Productor"]].to_csv(f"{OUT}/DimProductor.csv", index=False)
pd.DataFrame({"TramoKey": [1, 2, 3, 4], "Tramo": ["1-30 días", "31-60 días", "61-90 días", "+90 días"],
              "MinDias": [1, 31, 61, 91], "MaxDias": [30, 60, 90, 99999]}).to_csv(f"{OUT}/DimTramoMora.csv", index=False)
pd.DataFrame({"VentanaKey": [1, 2, 3], "Ventana": ["Próximos 30 días", "31 a 60 días", "61 a 90 días"],
              "Desde": [1, 31, 61], "Hasta": [30, 60, 90]}).to_csv(f"{OUT}/DimVentana.csv", index=False)

# ---------------- control numbers ----------------
a = pd.Timestamp(ASOF)
for df, cols in [(P, ["FechaInicio", "FechaFin", "FechaBaja"]), (C, ["Vencimiento", "FechaPago", "FechaLiquidacion"]),
                 (S, ["FechaSiniestro", "FechaPago"])]:
    for col in cols: df[col] = pd.to_datetime(df[col])
vig = P[(P.FechaInicio <= a) & (P.FechaFin > a) & (P.FechaBaja.isna() | (P.FechaBaja > a))]
print("policies", len(P), "cuotas", len(C), "siniestros", len(S), "clientes", len(CLI))
print("vigentes", len(vig), "prima cartera", round(vig.PrimaAnual.sum() / 1e6, 1), "M  comision",
      round((vig.PrimaAnual * vig.ComisionPct).sum() / 1e6, 1), "M")
print(vig.groupby("RamoKey").PrimaAnual.sum().div(1e6).round(1).to_dict())
v = P[P.Renovada.notna()]
v = v.assign(y=v.FechaFin.dt.year)
print("renov % by year\n", v.groupby(["y"]).Renovada.mean().round(3).to_dict())
print("auto renov by year", v[v.RamoKey == 1].groupby("y").Renovada.mean().round(3).to_dict())
l12 = v[(v.FechaFin > a - pd.Timedelta(days=365))]
print("renov 12m", round(l12.Renovada.mean(), 3), l12.groupby("ProductorKey").Renovada.mean().round(3).to_dict())
for n in (30, 60, 90):
    x = vig[(vig.FechaFin > a) & (vig.FechaFin <= a + pd.Timedelta(days=n))]
    print(f"vencen {n}d", len(x), round(x.PrimaPoliza.sum() / 1e6, 1), "M com", round((x.PrimaPoliza * x.ComisionPct).sum() / 1e6, 1))
due = C[(C.Vencimiento <= a) & C.FechaPago.isna()]
due = due[due.PolizaID.isin(vig.PolizaID)]
print("mora $", round(due.Monto.sum() / 1e6, 1), "M clientes", due.ClienteKey.nunique(),
      "polizas riesgo", (due.groupby("PolizaID").size() >= 2).sum())
print(due.merge(CLI[["ClienteKey", "FormaPago"]]).groupby("FormaPago").Monto.sum().div(1e6).round(1).to_dict())
pend = C[C.FechaPago.notna() & C.FechaLiquidacion.isna()]
print("com pendiente", round(pend.Comision.sum() / 1e6, 1), pend.groupby("AseguradoraKey").Comision.sum().div(1e6).round(1).to_dict())
y = C[C.FechaPago.dt.year == 2026].groupby(["AseguradoraKey", "RamoKey"]).Monto.sum()
s = S[(S.FechaSiniestro.dt.year == 2026) & (S.Estado != "Rechazado")].groupby(["AseguradoraKey", "RamoKey"]).Monto.sum()
lr = (s / y).unstack().round(2)
print("siniestralidad 2026\n", lr)
print("total LR 2026", round(S[(S.FechaSiniestro.dt.year == 2026) & (S.Estado != "Rechazado")].Monto.sum() / C[C.FechaPago.dt.year == 2026].Monto.sum(), 3))
for yy in (2024, 2025, 2026):
    t = pd.Timestamp(yy, 11, 30)
    vv = P[(P.FechaInicio <= t) & (P.FechaFin > t) & (P.FechaBaja.isna() | (P.FechaBaja > t))]
    print("vigentes", yy, len(vv), round(vv.PrimaAnual.sum() / 1e6))
print("prod share", vig.groupby("ProductorKey").PrimaAnual.sum().div(vig.PrimaAnual.sum()).round(3).to_dict())
print("anuladas falta pago by FP", P[P.MotivoBaja == "Falta de pago"].merge(CLI[["ClienteKey", "FormaPago"]]).FormaPago.value_counts().to_dict())
