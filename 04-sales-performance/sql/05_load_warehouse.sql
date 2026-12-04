-- Andes Industrial Supply · Sales Performance (portfolio project, synthetic data)
-- Run in SSMS against localhost\SQLEXPRESS, in order: 01 → 06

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
