-- Andes Industrial Supply · Sales Performance (portfolio project, synthetic data)
-- Run in SSMS against localhost\SQLEXPRESS, in order: 01 → 06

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
