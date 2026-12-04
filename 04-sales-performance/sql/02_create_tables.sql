-- Andes Industrial Supply · Sales Performance (portfolio project, synthetic data)
-- Run in SSMS against localhost\SQLEXPRESS, in order: 01 → 06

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
