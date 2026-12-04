-- Andes Industrial Supply · Sales Performance (portfolio project, synthetic data)
-- Run in SSMS against localhost\SQLEXPRESS, in order: 01 → 06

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
