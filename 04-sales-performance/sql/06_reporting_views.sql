-- Andes Industrial Supply · Sales Performance (portfolio project, synthetic data)
-- Run in SSMS against localhost\SQLEXPRESS, in order: 01 → 06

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
