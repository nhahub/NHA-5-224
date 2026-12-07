USE EGX_DB;
GO

ALTER TABLE dbo.Dim_Company ADD CONSTRAINT PK_Dim_Company PRIMARY KEY (symbol);
ALTER TABLE dbo.Dim_Date    ADD CONSTRAINT PK_Dim_Date    PRIMARY KEY ([Date]);
ALTER TABLE dbo.Dim_Index   ADD CONSTRAINT PK_Dim_Index   PRIMARY KEY (index_code);
ALTER TABLE dbo.Dim_Macro   ADD CONSTRAINT PK_Dim_Macro   PRIMARY KEY (indicator_code);
GO

ALTER TABLE dbo.Fact_Prices    ADD CONSTRAINT FK_Prices_Company  FOREIGN KEY (symbol)         REFERENCES dbo.Dim_Company(symbol);
ALTER TABLE dbo.Fact_Prices    ADD CONSTRAINT FK_Prices_Date     FOREIGN KEY (datetime)       REFERENCES dbo.Dim_Date([Date]);
ALTER TABLE dbo.Fact_Indices   ADD CONSTRAINT FK_Indices_Index   FOREIGN KEY (index_code)     REFERENCES dbo.Dim_Index(index_code);
ALTER TABLE dbo.Fact_Indices   ADD CONSTRAINT FK_Indices_Date    FOREIGN KEY (datetime)       REFERENCES dbo.Dim_Date([Date]);
ALTER TABLE dbo.Fact_Macro     ADD CONSTRAINT FK_Macro_Indicator FOREIGN KEY (indicator_code) REFERENCES dbo.Dim_Macro(indicator_code);
ALTER TABLE dbo.Fact_Macro     ADD CONSTRAINT FK_Macro_Date      FOREIGN KEY ([date])         REFERENCES dbo.Dim_Date([Date]);
ALTER TABLE dbo.Fact_Dividends ADD CONSTRAINT FK_Div_Company     FOREIGN KEY (symbol)         REFERENCES dbo.Dim_Company(symbol);
ALTER TABLE dbo.Fact_FinBS     ADD CONSTRAINT FK_BS_Company      FOREIGN KEY (symbol)         REFERENCES dbo.Dim_Company(symbol);
ALTER TABLE dbo.Fact_FinIS     ADD CONSTRAINT FK_IS_Company      FOREIGN KEY (symbol)         REFERENCES dbo.Dim_Company(symbol);
ALTER TABLE dbo.Fact_FinCF     ADD CONSTRAINT FK_CF_Company      FOREIGN KEY (symbol)         REFERENCES dbo.Dim_Company(symbol);
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Fact_FinBS f LEFT JOIN dbo.Dim_Date d ON d.[Date] = f.EndDate WHERE d.[Date] IS NULL)
BEGIN
    ALTER TABLE dbo.Fact_FinBS ADD CONSTRAINT FK_BS_Date FOREIGN KEY (EndDate) REFERENCES dbo.Dim_Date([Date]);
END
IF NOT EXISTS (SELECT 1 FROM dbo.Fact_FinIS f LEFT JOIN dbo.Dim_Date d ON d.[Date] = f.EndDate WHERE d.[Date] IS NULL)
BEGIN
    ALTER TABLE dbo.Fact_FinIS ADD CONSTRAINT FK_IS_Date FOREIGN KEY (EndDate) REFERENCES dbo.Dim_Date([Date]);
END
IF NOT EXISTS (SELECT 1 FROM dbo.Fact_FinCF f LEFT JOIN dbo.Dim_Date d ON d.[Date] = f.EndDate WHERE d.[Date] IS NULL)
BEGIN
    ALTER TABLE dbo.Fact_FinCF ADD CONSTRAINT FK_CF_Date FOREIGN KEY (EndDate) REFERENCES dbo.Dim_Date([Date]);
END
IF NOT EXISTS (SELECT 1 FROM dbo.Fact_Dividends f LEFT JOIN dbo.Dim_Date d ON d.[Date] = f.Coupon_Date_ISO
               WHERE f.Coupon_Date_ISO IS NOT NULL AND d.[Date] IS NULL)
BEGIN
    ALTER TABLE dbo.Fact_Dividends ADD CONSTRAINT FK_Div_Date FOREIGN KEY (Coupon_Date_ISO) REFERENCES dbo.Dim_Date([Date]);
END
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Fact_Prices GROUP BY symbol, datetime HAVING COUNT(*) > 1)
    ALTER TABLE dbo.Fact_Prices ADD CONSTRAINT PK_Fact_Prices PRIMARY KEY CLUSTERED (symbol, datetime);
ELSE BEGIN
    CREATE INDEX IX_Prices_Symbol_Date ON dbo.Fact_Prices(symbol, datetime) INCLUDE ([close], volume);
END
CREATE INDEX IX_Prices_Date ON dbo.Fact_Prices(datetime) INCLUDE (symbol, [close], volume);

IF NOT EXISTS (SELECT 1 FROM dbo.Fact_Indices GROUP BY index_code, datetime HAVING COUNT(*) > 1)
    ALTER TABLE dbo.Fact_Indices ADD CONSTRAINT PK_Fact_Indices PRIMARY KEY CLUSTERED (index_code, datetime);
IF NOT EXISTS (SELECT 1 FROM dbo.Fact_Macro GROUP BY indicator_code, [date] HAVING COUNT(*) > 1)
    ALTER TABLE dbo.Fact_Macro ADD CONSTRAINT PK_Fact_Macro PRIMARY KEY CLUSTERED (indicator_code, [date]);
ELSE BEGIN
    CREATE INDEX IX_Macro_Ind_Date ON dbo.Fact_Macro(indicator_code, [date]) INCLUDE (value, available_from);
END

IF NOT EXISTS (SELECT 1 FROM dbo.Fact_FinIS GROUP BY symbol, EndDate HAVING COUNT(*) > 1)
    ALTER TABLE dbo.Fact_FinIS ADD CONSTRAINT PK_Fact_FinIS PRIMARY KEY CLUSTERED (symbol, EndDate);
ELSE BEGIN
    CREATE INDEX IX_FinIS_Symbol_End ON dbo.Fact_FinIS(symbol, EndDate);
END

IF NOT EXISTS (SELECT 1 FROM dbo.Fact_FinBS GROUP BY symbol, EndDate HAVING COUNT(*) > 1)
    ALTER TABLE dbo.Fact_FinBS ADD CONSTRAINT PK_Fact_FinBS PRIMARY KEY CLUSTERED (symbol, EndDate);
ELSE BEGIN
    CREATE INDEX IX_FinBS_Symbol_End ON dbo.Fact_FinBS(symbol, EndDate);
END

IF NOT EXISTS (SELECT 1 FROM dbo.Fact_FinCF GROUP BY symbol, EndDate HAVING COUNT(*) > 1)
    ALTER TABLE dbo.Fact_FinCF ADD CONSTRAINT PK_Fact_FinCF PRIMARY KEY CLUSTERED (symbol, EndDate);
ELSE BEGIN
    CREATE INDEX IX_FinCF_Symbol_End ON dbo.Fact_FinCF(symbol, EndDate);
END

CREATE INDEX IX_Div_Symbol_Date ON dbo.Fact_Dividends(symbol, Coupon_Date_ISO);
GO

CREATE OR ALTER VIEW dbo.vw_Dim_Date AS
SELECT d.*,
       d.[Year] * 100 + d.[Month] AS YearMonth,
       CASE WHEN DATEDIFF(DAY, '19000101', d.[Date]) % 7 IN (4, 5) THEN 1 ELSE 0 END AS IsWeekendEG
FROM dbo.Dim_Date d;
GO

CREATE OR ALTER VIEW dbo.vw_Latest_Price AS
SELECT symbol, datetime AS last_trade_date, [close], prev_close,
       ROUND(([close] - prev_close) / NULLIF(prev_close, 0) * 100, 2) AS change_pct, volume
FROM (
    SELECT symbol, datetime, [close], volume,
           LAG([close]) OVER (PARTITION BY symbol ORDER BY datetime) AS prev_close,
           ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY datetime DESC) AS rn
    FROM dbo.Fact_Prices
) x
WHERE rn = 1;
GO

SELECT fk.name AS relationship, OBJECT_NAME(fk.parent_object_id) AS fact_or_child,
       OBJECT_NAME(fk.referenced_object_id) AS dimension_or_parent,
       CASE fk.is_not_trusted WHEN 0 THEN 'trusted' ELSE 'NOT trusted' END AS trust
FROM sys.foreign_keys fk
ORDER BY dimension_or_parent, fact_or_child;
GO
