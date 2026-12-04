"""Writes the SQL Server scripts for the AndesSales database (dashboard 4)."""
import sys, os
import pandas as pd

DATA, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)


def w(name, text):
    with open(f"{OUT}/{name}", "w", encoding="utf-8-sig", newline="\r\n") as f:  # BOM so SSMS reads accents
        f.write(text.strip() + "\n")


HDR = "-- Andes Industrial Supply · Sales Performance (portfolio project, synthetic data)\n-- Run in SSMS against localhost\\SQLEXPRESS, in order: 01 → 06\n"

w("01_create_database.sql", HDR + """
IF DB_ID(N'AndesSales') IS NULL
    CREATE DATABASE AndesSales;
GO
USE AndesSales;
GO
IF SCHEMA_ID(N'stg') IS NULL EXEC (N'CREATE SCHEMA stg');   -- raw extracts, loaded as received
GO
IF SCHEMA_ID(N'dq')  IS NULL EXEC (N'CREATE SCHEMA dq');    -- data-quality rules and issue log
GO
IF SCHEMA_ID(N'dw')  IS NULL EXEC (N'CREATE SCHEMA dw');    -- clean star schema
GO
IF SCHEMA_ID(N'rpt') IS NULL EXEC (N'CREATE SCHEMA rpt');   -- views consumed by Power BI
GO
""")

w("02_create_tables.sql", HDR + """
USE AndesSales;
GO
-- drop in dependency order so the script can be re-run
DROP VIEW  IF EXISTS rpt.FactSales, rpt.FactSalesPlan, rpt.DimCustomer, rpt.DimProduct, rpt.DimDate,
                     rpt.DimRegion, rpt.DimBusinessUnit, rpt.DataQuality;
DROP TABLE IF EXISTS dw.FactSales, dw.FactSalesPlan, dw.DimCustomer, dw.DimProduct, dw.DimDate,
                     dw.DimRegion, dw.DimBusinessUnit, dq.Issue,
                     stg.SalesLine, stg.SalesPlan, stg.Product, stg.Customer, stg.CustomerChange;
GO

/* ---------- staging: exactly as the source systems deliver it ---------- */
CREATE TABLE stg.Product (
    ProductCode    NVARCHAR(20)  NOT NULL,
    ProductName    NVARCHAR(100) NOT NULL,
    Category       NVARCHAR(50)  NOT NULL,
    BusinessUnitKey INT          NOT NULL,
    UnitOfMeasure  NVARCHAR(10)  NOT NULL,
    ListPrice2024  DECIMAL(12,2) NOT NULL
);
CREATE TABLE stg.Customer (
    CustomerCode   NVARCHAR(20)  NOT NULL,
    CustomerName   NVARCHAR(120) NOT NULL,
    Country        NVARCHAR(40)  NOT NULL
);
-- CRM change log: one row each time a customer's account manager, segment or terms change
CREATE TABLE stg.CustomerChange (
    CustomerCode   NVARCHAR(20)  NOT NULL,
    EffectiveDate  DATE          NOT NULL,
    AccountManager NVARCHAR(60)  NOT NULL,
    Segment        NVARCHAR(20)  NOT NULL,
    PaymentTerms   INT           NOT NULL
);
CREATE TABLE stg.SalesLine (
    StgRowID       INT IDENTITY(1,1) PRIMARY KEY,
    InvoiceID      NVARCHAR(20)  NULL,
    LineNumber     INT           NULL,
    InvoiceDate    DATE          NULL,
    CustomerCode   NVARCHAR(20)  NULL,
    ProductCode    NVARCHAR(20)  NULL,
    RegionKey      INT           NULL,
    BusinessUnitKey INT          NULL,
    Quantity       INT           NULL,
    UnitListPrice  DECIMAL(12,2) NULL,
    NetAmount      DECIMAL(14,2) NULL,
    CostAmount     DECIMAL(14,2) NULL,
    DQStatus       NVARCHAR(10)  NULL      -- set by 04_data_quality.sql: OK / REJECTED
);
CREATE TABLE stg.SalesPlan (
    Scenario       NVARCHAR(10)  NOT NULL,  -- Budget / Forecast
    MonthStart     DATE          NOT NULL,
    RegionKey      INT           NOT NULL,
    BusinessUnitKey INT          NOT NULL,
    Revenue        DECIMAL(14,2) NOT NULL,
    COGS           DECIMAL(14,2) NOT NULL
);

/* ---------- data quality log ---------- */
CREATE TABLE dq.Issue (
    IssueID        INT IDENTITY(1,1) PRIMARY KEY,
    RunAt          DATETIME2(0)  NOT NULL DEFAULT SYSDATETIME(),
    RuleName       NVARCHAR(60)  NOT NULL,
    StgRowID       INT           NOT NULL,
    Detail         NVARCHAR(200) NULL
);

/* ---------- warehouse (star schema) ---------- */
CREATE TABLE dw.DimDate (
    [Date]         DATE          NOT NULL PRIMARY KEY,
    [Year]         INT           NOT NULL,
    [Quarter]      NVARCHAR(2)   NOT NULL,
    MonthNum       INT           NOT NULL,
    MonthName      NVARCHAR(3)   NOT NULL,
    YearMonth      NVARCHAR(7)   NOT NULL,
    MonthStart     DATE          NOT NULL
);
CREATE TABLE dw.DimRegion (
    RegionKey      INT           NOT NULL PRIMARY KEY,
    Country        NVARCHAR(40)  NOT NULL,
    Cluster        NVARCHAR(40)  NOT NULL
);
CREATE TABLE dw.DimBusinessUnit (
    BusinessUnitKey INT          NOT NULL PRIMARY KEY,
    BusinessUnit   NVARCHAR(40)  NOT NULL
);
CREATE TABLE dw.DimProduct (
    ProductKey     INT IDENTITY(1,1) PRIMARY KEY,
    ProductCode    NVARCHAR(20)  NOT NULL UNIQUE,
    ProductName    NVARCHAR(100) NOT NULL,
    Category       NVARCHAR(50)  NOT NULL,
    BusinessUnitKey INT          NOT NULL REFERENCES dw.DimBusinessUnit (BusinessUnitKey),
    UnitOfMeasure  NVARCHAR(10)  NOT NULL
);
-- Slowly Changing Dimension Type 2: one row per version of each customer
CREATE TABLE dw.DimCustomer (
    CustomerSK     INT IDENTITY(1,1) PRIMARY KEY,   -- surrogate key (one per version)
    CustomerCode   NVARCHAR(20)  NOT NULL,          -- business key
    CustomerName   NVARCHAR(120) NOT NULL,
    Country        NVARCHAR(40)  NOT NULL,
    Segment        NVARCHAR(20)  NOT NULL,
    AccountManager NVARCHAR(60)  NOT NULL,
    PaymentTerms   INT           NOT NULL,
    ValidFrom      DATE          NOT NULL,
    ValidTo        DATE          NOT NULL,
    IsCurrent      BIT           NOT NULL
);
CREATE TABLE dw.FactSales (
    SalesLineID    INT IDENTITY(1,1) PRIMARY KEY,
    InvoiceID      NVARCHAR(20)  NOT NULL,
    LineNumber     INT           NOT NULL,
    InvoiceDate    DATE          NOT NULL REFERENCES dw.DimDate ([Date]),
    CustomerSK     INT           NOT NULL REFERENCES dw.DimCustomer (CustomerSK),
    ProductKey     INT           NOT NULL REFERENCES dw.DimProduct (ProductKey),
    RegionKey      INT           NOT NULL REFERENCES dw.DimRegion (RegionKey),
    BusinessUnitKey INT          NOT NULL REFERENCES dw.DimBusinessUnit (BusinessUnitKey),
    Quantity       INT           NOT NULL,
    UnitListPrice  DECIMAL(12,2) NOT NULL,
    GrossAmount    AS CAST(Quantity * UnitListPrice AS DECIMAL(14,2)) PERSISTED,
    NetAmount      DECIMAL(14,2) NOT NULL,
    CostAmount     DECIMAL(14,2) NOT NULL,
    CONSTRAINT UQ_FactSales_Line UNIQUE (InvoiceID, LineNumber)
);
CREATE TABLE dw.FactSalesPlan (
    Scenario       NVARCHAR(10)  NOT NULL,
    MonthStart     DATE          NOT NULL,
    RegionKey      INT           NOT NULL REFERENCES dw.DimRegion (RegionKey),
    BusinessUnitKey INT          NOT NULL REFERENCES dw.DimBusinessUnit (BusinessUnitKey),
    Revenue        DECIMAL(14,2) NOT NULL,
    COGS           DECIMAL(14,2) NOT NULL,
    CONSTRAINT PK_FactSalesPlan PRIMARY KEY (Scenario, MonthStart, RegionKey, BusinessUnitKey)
);
GO
PRINT 'Tables created.';
""")


# ---------------- 03: staging load (generated INSERTs) ----------------
def lit(v, kind):
    if v is None or (isinstance(v, float) and pd.isna(v)) or (kind == "s" and v == "" and False):
        return "NULL"
    if kind == "s": return "N'" + str(v).replace("'", "''") + "'"
    if kind == "d": return "NULL" if pd.isna(v) or v in ("None", "") else f"'{v}'"
    if kind == "i": return str(int(v))
    return f"{float(v):.2f}"


def inserts(table, cols, kinds, df, batch=900):
    out = [f"PRINT 'Loading {table} ({len(df)} rows)...';"]
    rows = df[cols].itertuples(index=False)
    buf = []
    for i, r in enumerate(rows, 1):
        buf.append("(" + ", ".join(lit(v, k) for v, k in zip(r, kinds)) + ")")
        if len(buf) == batch:
            out.append(f"INSERT INTO {table} ({', '.join(cols)}) VALUES\n" + ",\n".join(buf) + ";")
            buf = []
    if buf: out.append(f"INSERT INTO {table} ({', '.join(cols)}) VALUES\n" + ",\n".join(buf) + ";")
    return "\n".join(out)


prod = pd.read_csv(f"{DATA}/products.csv")
cus = pd.read_csv(f"{DATA}/customers.csv")
chg = pd.read_csv(f"{DATA}/customer_changes.csv")
sl = pd.read_csv(f"{DATA}/sales_lines_extract.csv", keep_default_na=False, na_values=[])
sl["InvoiceDate"] = sl.InvoiceDate.replace({"": None})
sl = sl.rename(columns={"LineNo": "LineNumber"})
plan = pd.read_csv(f"{DATA}/sales_plan.csv")

load = [HDR, "USE AndesSales;", "SET NOCOUNT ON;", "GO",
        "TRUNCATE TABLE stg.Product; TRUNCATE TABLE stg.Customer; TRUNCATE TABLE stg.CustomerChange;",
        "TRUNCATE TABLE stg.SalesLine; TRUNCATE TABLE stg.SalesPlan;", "GO",
        inserts("stg.Product", ["ProductCode", "ProductName", "Category", "BusinessUnitKey", "UnitOfMeasure", "ListPrice2024"],
                "sssisn", prod), "GO",
        inserts("stg.Customer", ["CustomerCode", "CustomerName", "Country"], "sss", cus), "GO",
        inserts("stg.CustomerChange", ["CustomerCode", "EffectiveDate", "AccountManager", "Segment", "PaymentTerms"],
                "sdssi", chg), "GO",
        inserts("stg.SalesPlan", ["Scenario", "MonthStart", "RegionKey", "BusinessUnitKey", "Revenue", "COGS"],
                "sdiinn", plan), "GO"]
cols = ["InvoiceID", "LineNumber", "InvoiceDate", "CustomerCode", "ProductCode", "RegionKey", "BusinessUnitKey",
        "Quantity", "UnitListPrice", "NetAmount", "CostAmount"]
for k in range(0, len(sl), 5000):   # GO every 5,000 rows keeps batches small for SSMS
    load += [inserts("stg.SalesLine", cols, "sidssiiinnn", sl.iloc[k:k + 5000]), "GO"]
load += ["SELECT 'stg.SalesLine' AS TableName, COUNT(*) AS Rows FROM stg.SalesLine",
         "UNION ALL SELECT 'stg.Customer', COUNT(*) FROM stg.Customer",
         "UNION ALL SELECT 'stg.CustomerChange', COUNT(*) FROM stg.CustomerChange",
         "UNION ALL SELECT 'stg.Product', COUNT(*) FROM stg.Product",
         "UNION ALL SELECT 'stg.SalesPlan', COUNT(*) FROM stg.SalesPlan;"]
w("03_load_staging.sql", "\n".join(load))

w("04_data_quality.sql", HDR + """
USE AndesSales;
SET NOCOUNT ON;
GO
/* Every rule logs the offending staging rows in dq.Issue. Rows with at least one issue are REJECTED
   and never reach the warehouse; everything else is marked OK. Re-running the script starts clean. */
DELETE FROM dq.Issue;
UPDATE stg.SalesLine SET DQStatus = NULL;

-- R1: exact duplicate line (same invoice + line number delivered twice) -> keep the first copy
WITH d AS (
    SELECT StgRowID, ROW_NUMBER() OVER (PARTITION BY InvoiceID, LineNumber ORDER BY StgRowID) AS rn
    FROM stg.SalesLine
)
INSERT INTO dq.Issue (RuleName, StgRowID, Detail)
SELECT N'R1 Duplicate line', StgRowID, N'Same InvoiceID + LineNumber already loaded'
FROM d WHERE rn > 1;

-- R2: missing invoice date
INSERT INTO dq.Issue (RuleName, StgRowID, Detail)
SELECT N'R2 Missing invoice date', StgRowID, CONCAT(N'Invoice ', InvoiceID)
FROM stg.SalesLine WHERE InvoiceDate IS NULL;

-- R3: product code not in the product master
INSERT INTO dq.Issue (RuleName, StgRowID, Detail)
SELECT N'R3 Unknown product', s.StgRowID, CONCAT(N'ProductCode = ''', s.ProductCode, N'''')
FROM stg.SalesLine s
WHERE NOT EXISTS (SELECT 1 FROM stg.Product p WHERE p.ProductCode = s.ProductCode);

-- R4: customer code not in the customer master
INSERT INTO dq.Issue (RuleName, StgRowID, Detail)
SELECT N'R4 Unknown customer', s.StgRowID, CONCAT(N'CustomerCode = ''', s.CustomerCode, N'''')
FROM stg.SalesLine s
WHERE NOT EXISTS (SELECT 1 FROM stg.Customer c WHERE c.CustomerCode = s.CustomerCode);

-- R5: zero or negative quantity on a sales line
INSERT INTO dq.Issue (RuleName, StgRowID, Detail)
SELECT N'R5 Non-positive quantity', StgRowID, CONCAT(N'Quantity = ', Quantity)
FROM stg.SalesLine WHERE Quantity IS NULL OR Quantity <= 0;

-- R6: net amount above list value or negative (pricing error)
INSERT INTO dq.Issue (RuleName, StgRowID, Detail)
SELECT N'R6 Price outside range', StgRowID, CONCAT(N'Net ', NetAmount, N' vs list ', Quantity * UnitListPrice)
FROM stg.SalesLine
WHERE Quantity > 0 AND (NetAmount < 0 OR NetAmount > Quantity * UnitListPrice * 1.02);

UPDATE s SET DQStatus = CASE WHEN EXISTS (SELECT 1 FROM dq.Issue i WHERE i.StgRowID = s.StgRowID)
                             THEN N'REJECTED' ELSE N'OK' END
FROM stg.SalesLine s;

-- summary
SELECT RuleName, COUNT(*) AS IssuesFound FROM dq.Issue GROUP BY RuleName ORDER BY RuleName;
SELECT DQStatus, COUNT(*) AS Rows, SUM(NetAmount) AS NetAmount FROM stg.SalesLine GROUP BY DQStatus;
""")

w("05_load_warehouse.sql", HDR + """
USE AndesSales;
SET NOCOUNT ON;
GO
DELETE FROM dw.FactSales; DELETE FROM dw.FactSalesPlan;
DELETE FROM dw.DimCustomer; DELETE FROM dw.DimProduct; DELETE FROM dw.DimDate;
DELETE FROM dw.DimRegion; DELETE FROM dw.DimBusinessUnit;
-- restart surrogate keys at 1 when the script is re-run
IF (SELECT last_value FROM sys.identity_columns WHERE object_id = OBJECT_ID('dw.DimCustomer')) IS NOT NULL
    DBCC CHECKIDENT ('dw.DimCustomer', RESEED, 0) WITH NO_INFOMSGS;
IF (SELECT last_value FROM sys.identity_columns WHERE object_id = OBJECT_ID('dw.DimProduct')) IS NOT NULL
    DBCC CHECKIDENT ('dw.DimProduct', RESEED, 0) WITH NO_INFOMSGS;
IF (SELECT last_value FROM sys.identity_columns WHERE object_id = OBJECT_ID('dw.FactSales')) IS NOT NULL
    DBCC CHECKIDENT ('dw.FactSales', RESEED, 0) WITH NO_INFOMSGS;
GO

-- calendar 2024-2026
WITH n AS (
    SELECT TOP (DATEDIFF(DAY, '2024-01-01', '2026-12-31') + 1)
           ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) - 1 AS i
    FROM sys.all_objects a CROSS JOIN sys.all_objects b
), d AS (SELECT DATEADD(DAY, i, CAST('2024-01-01' AS DATE)) AS dt FROM n)
INSERT INTO dw.DimDate ([Date], [Year], [Quarter], MonthNum, MonthName, YearMonth, MonthStart)
SELECT dt, YEAR(dt), CONCAT('Q', DATEPART(QUARTER, dt)), MONTH(dt),
       SUBSTRING('JanFebMarAprMayJunJulAugSepOctNovDec', (MONTH(dt) - 1) * 3 + 1, 3), FORMAT(dt, 'yyyy-MM'), DATEFROMPARTS(YEAR(dt), MONTH(dt), 1)
FROM d;

INSERT INTO dw.DimRegion VALUES (1, N'Argentina', N'Southern Cone'), (2, N'Chile', N'Southern Cone'),
                                (3, N'Brazil', N'Brazil'), (4, N'Mexico', N'North');
INSERT INTO dw.DimBusinessUnit VALUES (1, N'Pumps & Valves'), (2, N'Safety Equipment'), (3, N'Field Services');

INSERT INTO dw.DimProduct (ProductCode, ProductName, Category, BusinessUnitKey, UnitOfMeasure)
SELECT ProductCode, ProductName, Category, BusinessUnitKey, UnitOfMeasure FROM stg.Product ORDER BY ProductCode;

-- SCD Type 2: each change in the CRM log opens a new version and closes the previous one
INSERT INTO dw.DimCustomer (CustomerCode, CustomerName, Country, Segment, AccountManager, PaymentTerms,
                            ValidFrom, ValidTo, IsCurrent)
SELECT ch.CustomerCode, c.CustomerName, c.Country, ch.Segment, ch.AccountManager, ch.PaymentTerms,
       ch.EffectiveDate,
       ISNULL(DATEADD(DAY, -1, LEAD(ch.EffectiveDate) OVER (PARTITION BY ch.CustomerCode ORDER BY ch.EffectiveDate)),
              '9999-12-31'),
       CASE WHEN LEAD(ch.EffectiveDate) OVER (PARTITION BY ch.CustomerCode ORDER BY ch.EffectiveDate) IS NULL
            THEN 1 ELSE 0 END
FROM stg.CustomerChange ch
JOIN stg.Customer c ON c.CustomerCode = ch.CustomerCode
ORDER BY ch.CustomerCode, ch.EffectiveDate;

-- facts: only rows that passed the data-quality rules; each line points to the customer version valid on its date
INSERT INTO dw.FactSales (InvoiceID, LineNumber, InvoiceDate, CustomerSK, ProductKey, RegionKey, BusinessUnitKey,
                          Quantity, UnitListPrice, NetAmount, CostAmount)
SELECT s.InvoiceID, s.LineNumber, s.InvoiceDate, dc.CustomerSK, dp.ProductKey, s.RegionKey, s.BusinessUnitKey,
       s.Quantity, s.UnitListPrice, s.NetAmount, s.CostAmount
FROM stg.SalesLine s
JOIN dw.DimProduct  dp ON dp.ProductCode = s.ProductCode
JOIN dw.DimCustomer dc ON dc.CustomerCode = s.CustomerCode
                      AND s.InvoiceDate BETWEEN dc.ValidFrom AND dc.ValidTo
WHERE s.DQStatus = N'OK';

INSERT INTO dw.FactSalesPlan SELECT Scenario, MonthStart, RegionKey, BusinessUnitKey, Revenue, COGS FROM stg.SalesPlan;
GO

-- reconciliation: net sales by year must equal the P&L net revenue of project 01
SELECT YEAR(InvoiceDate) AS [Year], COUNT(*) AS Lines, SUM(NetAmount) AS NetSales, SUM(CostAmount) AS COGS,
       CAST(1 - SUM(CostAmount) / SUM(NetAmount) AS DECIMAL(5,3)) AS GrossMarginPct
FROM dw.FactSales GROUP BY YEAR(InvoiceDate) ORDER BY [Year];
SELECT COUNT(*) AS CustomerVersions, SUM(CAST(IsCurrent AS INT)) AS CurrentRows FROM dw.DimCustomer;
""")

w("06_reporting_views.sql", HDR + """
USE AndesSales;
GO
CREATE OR ALTER VIEW rpt.FactSales AS
SELECT InvoiceID, LineNumber, InvoiceDate, CustomerSK, ProductKey, RegionKey, BusinessUnitKey,
       Quantity, GrossAmount, NetAmount, CostAmount
FROM dw.FactSales;
GO
CREATE OR ALTER VIEW rpt.FactSalesPlan AS
SELECT Scenario, MonthStart, RegionKey, BusinessUnitKey, Revenue, COGS FROM dw.FactSalesPlan;
GO
CREATE OR ALTER VIEW rpt.DimCustomer AS
SELECT CustomerSK, CustomerCode, CustomerName, Country, Segment, AccountManager, PaymentTerms,
       ValidFrom, NULLIF(ValidTo, '9999-12-31') AS ValidTo, CAST(IsCurrent AS INT) AS IsCurrent
FROM dw.DimCustomer;
GO
CREATE OR ALTER VIEW rpt.DimProduct AS
SELECT ProductKey, ProductCode, ProductName, Category, BusinessUnitKey, UnitOfMeasure FROM dw.DimProduct;
GO
CREATE OR ALTER VIEW rpt.DimDate AS
SELECT [Date], [Year], [Quarter], MonthNum, MonthName, YearMonth, MonthStart FROM dw.DimDate;
GO
CREATE OR ALTER VIEW rpt.DimRegion AS SELECT RegionKey, Country, Cluster FROM dw.DimRegion;
GO
CREATE OR ALTER VIEW rpt.DimBusinessUnit AS SELECT BusinessUnitKey, BusinessUnit FROM dw.DimBusinessUnit;
GO
CREATE OR ALTER VIEW rpt.DataQuality AS
SELECT RuleName, COUNT(*) AS RowsRejected FROM dq.Issue GROUP BY RuleName;
GO
SELECT 'Views ready' AS Status;
""")
for f in sorted(os.listdir(OUT)):
    print(f, os.path.getsize(f"{OUT}/{f}"))
