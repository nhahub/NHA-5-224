IF DB_ID('EGX_DB') IS NULL CREATE DATABASE EGX_DB;
GO
USE EGX_DB;
GO

DROP VIEW  IF EXISTS dbo.vw_Dim_Date;
DROP VIEW  IF EXISTS dbo.vw_Latest_Price;
DROP TABLE IF EXISTS dbo.Fact_FinIS;
DROP TABLE IF EXISTS dbo.Fact_FinCF;
DROP TABLE IF EXISTS dbo.Fact_FinBS;
DROP TABLE IF EXISTS dbo.Fact_Dividends;
DROP TABLE IF EXISTS dbo.Fact_Macro;
DROP TABLE IF EXISTS dbo.Fact_Indices;
DROP TABLE IF EXISTS dbo.Fact_Prices;
DROP TABLE IF EXISTS dbo.Dim_Macro;
DROP TABLE IF EXISTS dbo.Dim_Index;
DROP TABLE IF EXISTS dbo.Dim_Date;
DROP TABLE IF EXISTS dbo.Dim_Company;
GO

CREATE TABLE dbo.Dim_Company (
    [symbol] NVARCHAR(20) NOT NULL,
    [first_price] DATE,                 
    [description] NVARCHAR(255),
    [sector] NVARCHAR(100),
    [industry] NVARCHAR(150),
    [exchange] NVARCHAR(20),
    [currency] NVARCHAR(10),
    [isin] NVARCHAR(20),
    [ticker_currency] NVARCHAR(10)
);
GO

CREATE TABLE dbo.Dim_Date (
    [Date] DATE NOT NULL,
    [Year] INT,
    [Quarter] INT,
    [Month] INT,
    [MonthName] NVARCHAR(10),
    [WeekNumber] INT,
    [DayName] NVARCHAR(10)
);
GO

CREATE TABLE dbo.Dim_Index (
    [index_code] NVARCHAR(20) NOT NULL
);
GO

CREATE TABLE dbo.Dim_Macro (
    [indicator_code] NVARCHAR(60) NOT NULL,
    [name] NVARCHAR(255),
    [category] NVARCHAR(100),
    [unit] NVARCHAR(50),
    [frequency] NVARCHAR(5)
);
GO

CREATE TABLE dbo.Fact_Prices (
    [datetime] DATE NOT NULL,
    [symbol] NVARCHAR(20) NOT NULL,
    [open] DECIMAL(18,4),
    [high] DECIMAL(18,4),
    [low] DECIMAL(18,4),
    [close] DECIMAL(18,4),
    [volume] DECIMAL(24,4)
);
GO

CREATE TABLE dbo.Fact_Indices (
    [datetime] DATE NOT NULL,
    [open] DECIMAL(18,4),
    [high] DECIMAL(18,4),
    [low] DECIMAL(18,4),
    [close] DECIMAL(18,4),
    [volume] DECIMAL(24,4),
    [index_code] NVARCHAR(20) NOT NULL
);
GO

CREATE TABLE dbo.Fact_Macro (
    [indicator_code] NVARCHAR(60) NOT NULL,
    [date] DATE NOT NULL,
    [value] FLOAT,
    [frequency] NVARCHAR(5),
    [available_from] DATE,
    [quality_flag] NVARCHAR(50)
);
GO

CREATE TABLE dbo.Fact_Dividends (
    [symbol] NVARCHAR(20) NOT NULL,
    [Year] INT,
    [Coupon_Date_ISO] DATE,
    [Payment_Date_ISO] DATE,
    [Amount] DECIMAL(24,4)
);
GO

CREATE TABLE dbo.Fact_FinBS (
    [symbol] NVARCHAR(20) NOT NULL,
    [EndDate] DATE NOT NULL,
    [SourceDate] DATE,
    [TotalAssets] DECIMAL(24,4),
    [CurrentAssets] DECIMAL(24,4),
    [CashAndShortTermInvestments] DECIMAL(24,4),
    [NetReceivables] DECIMAL(24,4),
    [Inventory] DECIMAL(24,4),
    [NetPropertyPlantEquipment] DECIMAL(24,4),
    [TotalLiabilities] DECIMAL(24,4),
    [CurrentLiabilities] DECIMAL(24,4),
    [AccountsPayable] DECIMAL(24,4),
    [ShortTermDebt] DECIMAL(24,4),
    [LongTermDebt] DECIMAL(24,4),
    [TotalDebt] DECIMAL(24,4),
    [TotalEquity] DECIMAL(24,4),
    [RetainedEarnings] DECIMAL(24,4),
    [CommonStock] DECIMAL(24,4),
    [CommonSharesOutstanding] DECIMAL(24,4),
    [TotalEquityIncludingMinorityInterest] DECIMAL(24,4)
);
GO

CREATE TABLE dbo.Fact_FinCF (
    [symbol] NVARCHAR(20) NOT NULL,
    [EndDate] DATE NOT NULL,
    [SourceDate] DATE,
    [OperatingCashFlow] DECIMAL(24,4),
    [InvestingCashFlow] DECIMAL(24,4),
    [FinancingCashFlow] DECIMAL(24,4),
    [NetChangeInCash] DECIMAL(24,4),
    [EndingCashBalance] DECIMAL(24,4),
    [CapitalExpenditures] DECIMAL(24,4),
    [ChangesInWorkingCapital] DECIMAL(24,4),
    [CashDividendsPaid] DECIMAL(24,4),
    [NetDebtIssuance] DECIMAL(24,4)
);
GO

CREATE TABLE dbo.Fact_FinIS (
    [symbol] NVARCHAR(20) NOT NULL,
    [EndDate] DATE NOT NULL,
    [SourceDate] DATE,
    [TotalRevenue] DECIMAL(24,4),
    [BankTotalRevenue] DECIMAL(24,4),
    [NetSales] DECIMAL(24,4),
    [CostOfRevenue] DECIMAL(24,4),
    [GrossProfit] DECIMAL(24,4),
    [SellingGeneralAdminExpenses] DECIMAL(24,4),
    [TotalOperatingExpenses] DECIMAL(24,4),
    [OperatingIncome] DECIMAL(24,4),
    [NetInterestIncome] DECIMAL(24,4),
    [IncomeBeforeTaxes] DECIMAL(24,4),
    [IncomeTaxExpense] DECIMAL(24,4),
    [MinorityInterest] DECIMAL(24,4),
    [NetIncome] DECIMAL(24,4),
    [IncomeAvailableToCommon] DECIMAL(24,4),
    [Depreciation] DECIMAL(24,4),
    [BasicWeightedAverageShares] DECIMAL(24,4),
    [DilutedWeightedAverageShares] DECIMAL(24,4),
    [BasicEPS] DECIMAL(18,6),
    [DilutedEPS] DECIMAL(18,6),
    [DividendPerShare] DECIMAL(18,6)
);
GO
