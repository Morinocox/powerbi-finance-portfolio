# Tablero de gestión para un broker de seguros — Power BI

**Cumbre Broker de Seguros** (empresa ficticia) · 2024–2026 · montos en pesos (ARS)
2.100 clientes · 9.383 pólizas · 67.118 cuotas · 617 siniestros · 5 aseguradoras · 6 productores

> Todos los datos son sintéticos, generados con Python (`scripts/gen_broker.py`). Los nombres de clientes,
> aseguradoras y productores son inventados y no corresponden a ninguna empresa ni persona real.
>
> *English: insurance-broker management dashboard (portfolio, renewals, collections, commissions, claims), in Spanish.*

![Cartera](images/01-cartera.png)

| Renovaciones | Cobranzas y comisiones |
|---|---|
| ![](images/02-renovaciones.png) | ![](images/03-cobranzas.png) |
| **Equipo y aseguradoras** | **Ficha del cliente (obtener detalles)** |
| ![](images/04-equipo.png) | ![](images/05-ficha-cliente.png) |

---

## El problema

Un broker chico o mediano suele llevar todo en una planilla de Excel que se actualiza a mano. Las preguntas
de todos los días tardan horas en responderse:

1. **¿Qué vence esta semana y a quién llamo primero?** Y cuánta comisión se pierde si no renueva.
2. **¿Quién me debe?** Cuotas impagas, clientes morosos y pólizas a punto de anularse por falta de pago.
3. **¿Qué me deben las aseguradoras?** Comisiones ganadas que todavía no se liquidaron.
4. **¿Con quién trabajo mejor?** Renovación por productor, siniestralidad por aseguradora y ramo.

## Hallazgos (al 30/11/2026)

| # | Hallazgo | Impacto |
|---|---|---|
| 1 | **La renovación de Automotor cayó del 88% al 74%** en 2026; el motivo principal de baja es el **precio** | Automotor es la mitad de la cartera |
| 2 | **638 pólizas vencen en los próximos 90 días**, con ARS 108 M de comisión en juego | La tabla ordena por urgencia: primero las que vencen en ≤15 días |
| 3 | **Los clientes que pagan con cupón/efectivo son el 20% de la cartera, pero generan el 75% de la deuda** y casi todas las anulaciones por falta de pago | Pasarlos a débito automático baja la morosidad |
| 4 | **Brújula Seguros tiene una siniestralidad del 74%** (83% en Automotor) contra 45–57% del resto | Riesgo de aumentos de tarifa o de rechazos |
| 5 | **Faro Seguros liquida comisiones a ~90 días**; el resto, a ~30 | Concentra un tercio de las comisiones pendientes de cobro (ARS 18 M de 55 M) |
| 6 | **Una productora concentra el 36% de la cartera**, y otro productor renueva apenas el 74% | Dependencia comercial y oportunidad de mejora |

## Páginas

| Página | Qué responde |
|---|---|
| **Cartera** | Prima en cartera, pólizas vigentes y comisión anual vs hace 12 meses · renovación vs objetivo · prima emitida por mes vs año anterior · cartera por ramo y aseguradora |
| **Renovaciones** | Qué vence en 30/60/90 días y cuánta comisión está en juego · lista de pólizas a vencer ordenada por urgencia · renovación por mes y por ramo · motivos de baja |
| **Cobranzas y comisiones** | Cuotas impagas por días de atraso y forma de pago · pólizas en riesgo de anulación · clientes morosos · comisiones pendientes de liquidar por aseguradora |
| **Equipo y aseguradoras** | Ranking de productores (cartera, nuevas, renovación) · aseguradoras (prima, siniestralidad, días de liquidación) · siniestralidad aseguradora × ramo |
| *Ficha del cliente* | Pólizas, pagos y siniestros de un cliente (clic derecho → obtener detalles) |

## Modelo de datos

Tres tablas de hechos (pólizas, cuotas, siniestros) que comparten las dimensiones de cliente, ramo,
aseguradora, productor y fecha. La fecha tiene varios roles: inicio y fin de la póliza, salida (baja),
vencimiento, pago y liquidación de cada cuota.

```
              DimCliente   DimRamo   DimAseguradora   DimProductor
                   │           │            │               │
      FactPolizas ─┼───────────┼────────────┼───────────────┤
      FactCuotas  ─┼───────────┼────────────┼───────────────┤
      FactSiniestros ──────────┴────────────┴───────────────┘
                   │
                DimFecha  (activas: inicio · vencimiento · siniestro;
                           inactivas: fin · salida · pago · liquidación)

DimVentana, DimTramoMora (desconectadas) → ventanas de vencimiento y tramos de atraso
```

## Técnicas usadas

- **Saldos a una fecha** (pólizas vigentes, deuda, comisiones pendientes) calculados desde los movimientos,
  para ver la foto de cualquier mes pasado
- **Fechas con varios roles** con `USERELATIONSHIP` (pago, liquidación, fin y salida de la póliza)
- **Tablas desconectadas** para ventanas de vencimiento (30/60/90 días) y tramos de atraso
- Tasa de renovación, morosidad, siniestralidad, comparación con hace 12 meses
- Formato condicional con medidas de color, obtener detalles (drillthrough) y segmentaciones sincronizadas
- Datos sintéticos en **Python** con inflación mensual, renovaciones, anulaciones por falta de pago y siniestros

## Estructura

```
03-broker-seguros/
├── README.md
├── data/                     archivos CSV
├── scripts/gen_broker.py     generador de datos sintéticos
├── dax/measures.dax          todas las medidas DAX
├── images/                   capturas
├── Broker_Seguros.pbip       proyecto de Power BI (abrir este archivo)
├── Broker_Seguros.Report/    definición del reporte (PBIR)
└── Broker_Seguros.SemanticModel/  modelo semántico (TMDL)
```

## Autor

**Miguel Baldera** — Finance & Data Analyst. [Portfolio](https://morinocox.github.io) ·
[LinkedIn](https://www.linkedin.com/in/miguel-baldera/)

## Cómo abrirlo

1. Instalá [Power BI Desktop](https://powerbi.microsoft.com/desktop/) (gratis).
2. Descargá el repositorio y abrí `Broker_Seguros.pbip`.
3. En Power Query, poné en el parámetro `DataFolder` la ruta completa de la carpeta `data` y hacé clic en **Actualizar**.
