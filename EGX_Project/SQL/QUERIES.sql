-- 04: EGX queries (SQL Server). Format: "-- [Group] Button name" then the query. The GUI reads this file.
-- [Overview] Total companies
SELECT COUNT(*) AS total_companies FROM Dim_Company;

-- [Overview] Companies per sector
SELECT sector, COUNT(*) AS companies FROM Dim_Company GROUP BY sector ORDER BY companies DESC;

-- [Overview] Companies per industry
SELECT industry, COUNT(*) AS companies FROM Dim_Company GROUP BY industry ORDER BY companies DESC;

-- [Overview] Data date range
SELECT MIN(datetime) AS first_day, MAX(datetime) AS last_day, COUNT(DISTINCT datetime) AS trading_days, COUNT(DISTINCT symbol) AS companies FROM Fact_Prices;

-- [Overview] Rows per table
SELECT t.name AS table_name, SUM(p.rows) AS row_count
FROM sys.tables t JOIN sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0, 1)
GROUP BY t.name ORDER BY t.name;

-- [Prices] Latest close per company
WITH x AS (
    SELECT symbol, datetime, [close],
           LAG([close]) OVER (PARTITION BY symbol ORDER BY datetime) AS prev_close,
           ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY datetime DESC) AS rn
    FROM Fact_Prices
)
SELECT x.symbol, c.description, x.datetime AS last_trade_date,
       ROUND((x.[close] - x.prev_close) / NULLIF(x.prev_close, 0) * 100, 2) AS change_pct, x.[close]
FROM x JOIN Dim_Company c ON c.symbol = x.symbol
WHERE x.rn = 1
ORDER BY x.[close] DESC;

-- [Prices] Top 10 by trading volume
SELECT TOP 10 p.symbol, c.description, SUM(p.volume) AS total_volume
FROM Fact_Prices p JOIN Dim_Company c ON c.symbol = p.symbol
GROUP BY p.symbol, c.description ORDER BY total_volume DESC;

-- [Prices] Top 10 gainers (last 30 days)
WITH last_d AS (SELECT MAX(datetime) AS d FROM Fact_Prices),
now_p AS (
    SELECT symbol, [close] AS c1, datetime AS d1,
           ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY datetime DESC) AS rn
    FROM Fact_Prices
),
old_p AS (
    SELECT p.symbol, p.[close] AS c0,
           ROW_NUMBER() OVER (PARTITION BY p.symbol ORDER BY p.datetime DESC) AS rn
    FROM Fact_Prices p CROSS JOIN last_d
    WHERE p.datetime <= DATEADD(DAY, -30, last_d.d)
)
SELECT TOP 10 a.symbol, c.description, b.c0 AS price_30d_ago, a.c1 AS price_now,
       ROUND((a.c1 - b.c0) / NULLIF(b.c0, 0) * 100, 2) AS change_pct
FROM now_p a
JOIN old_p b ON b.symbol = a.symbol AND b.rn = 1
JOIN Dim_Company c ON c.symbol = a.symbol
CROSS JOIN last_d
WHERE a.rn = 1 AND a.d1 >= DATEADD(DAY, -7, last_d.d)
ORDER BY change_pct DESC;

-- [Prices] Top 10 losers (last 30 days)
WITH last_d AS (SELECT MAX(datetime) AS d FROM Fact_Prices),
now_p AS (
    SELECT symbol, [close] AS c1, datetime AS d1,
           ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY datetime DESC) AS rn
    FROM Fact_Prices
),
old_p AS (
    SELECT p.symbol, p.[close] AS c0,
           ROW_NUMBER() OVER (PARTITION BY p.symbol ORDER BY p.datetime DESC) AS rn
    FROM Fact_Prices p CROSS JOIN last_d
    WHERE p.datetime <= DATEADD(DAY, -30, last_d.d)
)
SELECT TOP 10 a.symbol, c.description, b.c0 AS price_30d_ago, a.c1 AS price_now,
       ROUND((a.c1 - b.c0) / NULLIF(b.c0, 0) * 100, 2) AS change_pct
FROM now_p a
JOIN old_p b ON b.symbol = a.symbol AND b.rn = 1
JOIN Dim_Company c ON c.symbol = a.symbol
CROSS JOIN last_d
WHERE a.rn = 1 AND a.d1 >= DATEADD(DAY, -7, last_d.d)
ORDER BY change_pct ASC;

-- [Prices] Avg daily volume per sector by year
WITH daily AS (
    SELECT p.datetime, c.sector, SUM(p.volume) AS sector_volume
    FROM Fact_Prices p JOIN Dim_Company c ON c.symbol = p.symbol
    GROUP BY p.datetime, c.sector
)
SELECT d.[Year], x.sector, AVG(x.sector_volume) AS avg_daily_sector_volume
FROM daily x JOIN Dim_Date d ON d.[Date] = x.datetime
GROUP BY d.[Year], x.sector
ORDER BY d.[Year], avg_daily_sector_volume DESC;

-- [Prices] Monthly average close for COMI
SELECT d.[Year], d.[Month], ROUND(AVG(p.[close]), 2) AS avg_close
FROM Fact_Prices p JOIN Dim_Date d ON d.[Date] = p.datetime
WHERE p.symbol = 'COMI' GROUP BY d.[Year], d.[Month] ORDER BY d.[Year], d.[Month];

-- [Financials] Periods available per company
SELECT i.symbol, c.description, COUNT(*) AS periods, MIN(i.EndDate) AS first_period, MAX(i.EndDate) AS last_period
FROM Fact_FinIS i JOIN Dim_Company c ON c.symbol = i.symbol
GROUP BY i.symbol, c.description ORDER BY periods DESC;

-- [Financials] Top 10 companies by latest net income
SELECT TOP 10 i.symbol, c.description, i.EndDate, i.NetIncome
FROM Fact_FinIS i JOIN Dim_Company c ON c.symbol = i.symbol
WHERE i.EndDate = (SELECT MAX(EndDate) FROM Fact_FinIS WHERE symbol = i.symbol AND NetIncome IS NOT NULL)
  AND i.NetIncome IS NOT NULL
ORDER BY i.NetIncome DESC;

-- [Financials] Net margin by sector (latest year)
SELECT c.sector,
       ROUND(SUM(i.NetIncome) / NULLIF(SUM(COALESCE(i.TotalRevenue, i.BankTotalRevenue, i.NetSales)), 0) * 100, 2) AS net_margin_pct
FROM Fact_FinIS i JOIN Dim_Company c ON c.symbol = i.symbol
WHERE YEAR(i.EndDate) = (SELECT MAX(YEAR(EndDate)) FROM Fact_FinIS)
  AND i.NetIncome IS NOT NULL
  AND COALESCE(i.TotalRevenue, i.BankTotalRevenue, i.NetSales) IS NOT NULL
GROUP BY c.sector ORDER BY net_margin_pct DESC;

-- [Financials] Debt to equity (highest)
SELECT TOP 15 b.symbol, c.description, b.EndDate, b.TotalDebt, b.TotalEquity,
       ROUND(b.TotalDebt / NULLIF(b.TotalEquity, 0), 2) AS debt_to_equity
FROM Fact_FinBS b JOIN Dim_Company c ON c.symbol = b.symbol
WHERE b.EndDate = (SELECT MAX(EndDate) FROM Fact_FinBS WHERE symbol = b.symbol)
  AND b.TotalEquity > 0 AND b.TotalDebt IS NOT NULL
ORDER BY debt_to_equity DESC;

-- [Financials] ROE ranking (latest period, not annualized)
SELECT TOP 15 i.symbol, c.description, i.EndDate, ROUND(i.NetIncome / NULLIF(b.TotalEquity, 0) * 100, 2) AS roe_pct
FROM Fact_FinIS i
JOIN Fact_FinBS b ON b.symbol = i.symbol AND b.EndDate = i.EndDate
JOIN Dim_Company c ON c.symbol = i.symbol
WHERE i.EndDate = (SELECT MAX(EndDate) FROM Fact_FinIS WHERE symbol = i.symbol)
  AND b.TotalEquity > 0 AND i.NetIncome IS NOT NULL
ORDER BY roe_pct DESC;

-- [Financials] Free cash flow (latest, top 10)
SELECT TOP 10 f.symbol, c.description, f.EndDate, f.OperatingCashFlow, f.CapitalExpenditures,
       f.OperatingCashFlow - ABS(f.CapitalExpenditures) AS free_cash_flow
FROM Fact_FinCF f JOIN Dim_Company c ON c.symbol = f.symbol
WHERE f.EndDate = (SELECT MAX(EndDate) FROM Fact_FinCF WHERE symbol = f.symbol)
  AND f.OperatingCashFlow IS NOT NULL AND f.CapitalExpenditures IS NOT NULL
ORDER BY free_cash_flow DESC;

-- [Dividends] Dividends by year
SELECT [Year], COUNT(*) AS payments, COUNT(DISTINCT symbol) AS companies, ROUND(SUM(Amount), 2) AS total_amount
FROM Fact_Dividends GROUP BY [Year] ORDER BY [Year];

-- [Dividends] Top dividend payers
SELECT TOP 10 d.symbol, c.description, COUNT(*) AS payments, ROUND(SUM(d.Amount), 2) AS total_amount
FROM Fact_Dividends d JOIN Dim_Company c ON c.symbol = d.symbol
GROUP BY d.symbol, c.description ORDER BY total_amount DESC;

-- [Dividends] Companies that never paid
SELECT c.symbol, c.description, c.sector FROM Dim_Company c
WHERE NOT EXISTS (SELECT 1 FROM Fact_Dividends d WHERE d.symbol = c.symbol) ORDER BY c.sector, c.symbol;

-- [Indices] Latest level per index
WITH x AS (
    SELECT index_code, datetime, [close],
           LAG([close]) OVER (PARTITION BY index_code ORDER BY datetime) AS prev_close,
           ROW_NUMBER() OVER (PARTITION BY index_code ORDER BY datetime DESC) AS rn
    FROM Fact_Indices
)
SELECT index_code, datetime AS last_date, prev_close, [close],
       ROUND(([close] - prev_close) / NULLIF(prev_close, 0) * 100, 2) AS change_pct
FROM x WHERE rn = 1 ORDER BY index_code;

-- [Indices] Yearly return per index
WITH ye AS (
    SELECT index_code, YEAR(datetime) AS yr, [close],
           ROW_NUMBER() OVER (PARTITION BY index_code, YEAR(datetime) ORDER BY datetime DESC) AS rn
    FROM Fact_Indices
),
y AS (SELECT index_code, yr, [close] AS year_end_close FROM ye WHERE rn = 1)
SELECT cur.index_code, cur.yr, prev.year_end_close AS prev_year_close, cur.year_end_close,
       ROUND((cur.year_end_close / NULLIF(prev.year_end_close, 0) - 1) * 100, 2) AS return_pct
FROM y cur JOIN y prev ON prev.index_code = cur.index_code AND prev.yr = cur.yr - 1
ORDER BY cur.index_code, cur.yr;

-- [Macro] Latest value per indicator
SELECT m.indicator_code, dm.name, dm.unit, m.[date], m.available_from, m.quality_flag, m.value
FROM Fact_Macro m JOIN Dim_Macro dm ON dm.indicator_code = m.indicator_code
WHERE (m.available_from IS NULL OR m.available_from <= CAST(GETDATE() AS DATE))
  AND m.[date] = (SELECT MAX(m2.[date]) FROM Fact_Macro m2
                  WHERE m2.indicator_code = m.indicator_code
                    AND (m2.available_from IS NULL OR m2.available_from <= CAST(GETDATE() AS DATE)))
ORDER BY dm.category, dm.name;

-- [Macro] Coverage per indicator
SELECT dm.indicator_code, dm.name, dm.category, dm.frequency, COUNT(m.[date]) AS observations,
       MIN(m.[date]) AS first_date, MAX(m.[date]) AS last_date
FROM Dim_Macro dm LEFT JOIN Fact_Macro m ON m.indicator_code = dm.indicator_code
GROUP BY dm.indicator_code, dm.name, dm.category, dm.frequency
ORDER BY dm.category, dm.name;

-- [Quality] Missing values in income statement
SELECT COUNT(*) AS rows_total,
       SUM(CASE WHEN TotalRevenue IS NULL THEN 1 ELSE 0 END) AS null_revenue,
       SUM(CASE WHEN TotalRevenue IS NULL AND BankTotalRevenue IS NULL AND NetSales IS NULL THEN 1 ELSE 0 END) AS no_revenue_at_all,
       SUM(CASE WHEN NetIncome IS NULL THEN 1 ELSE 0 END) AS null_net_income,
       SUM(CASE WHEN BasicEPS IS NULL THEN 1 ELSE 0 END) AS null_eps
FROM Fact_FinIS;

-- [Quality] Dates missing from Dim_Date
SELECT 'Fact_Prices' AS source, COUNT(*) AS orphan_rows FROM Fact_Prices f LEFT JOIN Dim_Date d ON d.[Date] = f.datetime WHERE d.[Date] IS NULL
UNION ALL SELECT 'Fact_Indices', COUNT(*) FROM Fact_Indices f LEFT JOIN Dim_Date d ON d.[Date] = f.datetime WHERE d.[Date] IS NULL
UNION ALL SELECT 'Fact_Macro', COUNT(*) FROM Fact_Macro f LEFT JOIN Dim_Date d ON d.[Date] = f.[date] WHERE d.[Date] IS NULL
UNION ALL SELECT 'Fact_FinBS', COUNT(*) FROM Fact_FinBS f LEFT JOIN Dim_Date d ON d.[Date] = f.EndDate WHERE d.[Date] IS NULL
UNION ALL SELECT 'Fact_FinIS', COUNT(*) FROM Fact_FinIS f LEFT JOIN Dim_Date d ON d.[Date] = f.EndDate WHERE d.[Date] IS NULL
UNION ALL SELECT 'Fact_FinCF', COUNT(*) FROM Fact_FinCF f LEFT JOIN Dim_Date d ON d.[Date] = f.EndDate WHERE d.[Date] IS NULL
UNION ALL SELECT 'Fact_Dividends', COUNT(*) FROM Fact_Dividends f LEFT JOIN Dim_Date d ON d.[Date] = f.Coupon_Date_ISO WHERE f.Coupon_Date_ISO IS NOT NULL AND d.[Date] IS NULL;

-- [Quality] Duplicate keys
SELECT 'Fact_Prices' AS source, COUNT(*) AS duplicate_keys FROM (SELECT symbol, datetime FROM Fact_Prices GROUP BY symbol, datetime HAVING COUNT(*) > 1) x
UNION ALL SELECT 'Fact_Indices', COUNT(*) FROM (SELECT index_code, datetime FROM Fact_Indices GROUP BY index_code, datetime HAVING COUNT(*) > 1) x
UNION ALL SELECT 'Fact_Macro', COUNT(*) FROM (SELECT indicator_code, [date] FROM Fact_Macro GROUP BY indicator_code, [date] HAVING COUNT(*) > 1) x
UNION ALL SELECT 'Fact_FinIS', COUNT(*) FROM (SELECT symbol, EndDate FROM Fact_FinIS GROUP BY symbol, EndDate HAVING COUNT(*) > 1) x
UNION ALL SELECT 'Fact_FinBS', COUNT(*) FROM (SELECT symbol, EndDate FROM Fact_FinBS GROUP BY symbol, EndDate HAVING COUNT(*) > 1) x
UNION ALL SELECT 'Fact_FinCF', COUNT(*) FROM (SELECT symbol, EndDate FROM Fact_FinCF GROUP BY symbol, EndDate HAVING COUNT(*) > 1) x;

-- [Quality] Stale symbols (no price for 30+ days)
SELECT p.symbol, c.description, MAX(p.datetime) AS last_trade_date,
       DATEDIFF(DAY, MAX(p.datetime), (SELECT MAX(datetime) FROM Fact_Prices)) AS days_since_last_trade
FROM Fact_Prices p JOIN Dim_Company c ON c.symbol = p.symbol
GROUP BY p.symbol, c.description
HAVING DATEDIFF(DAY, MAX(p.datetime), (SELECT MAX(datetime) FROM Fact_Prices)) > 30
ORDER BY days_since_last_trade DESC;

-- [Quality] Future-dated rows
SELECT 'Fact_Prices' AS source, COUNT(*) AS future_rows FROM Fact_Prices WHERE datetime > CAST(GETDATE() AS DATE)
UNION ALL SELECT 'Fact_Indices', COUNT(*) FROM Fact_Indices WHERE datetime > CAST(GETDATE() AS DATE)
UNION ALL SELECT 'Fact_FinIS', COUNT(*) FROM Fact_FinIS WHERE EndDate > CAST(GETDATE() AS DATE);

-- [Quality] Data coverage per company
SELECT c.symbol, c.description, c.sector,
       CASE WHEN EXISTS (SELECT 1 FROM Fact_Prices   x WHERE x.symbol = c.symbol) THEN 1 ELSE 0 END AS has_prices,
       CASE WHEN EXISTS (SELECT 1 FROM Fact_FinIS    x WHERE x.symbol = c.symbol) THEN 1 ELSE 0 END AS has_income_stmt,
       CASE WHEN EXISTS (SELECT 1 FROM Fact_FinBS    x WHERE x.symbol = c.symbol) THEN 1 ELSE 0 END AS has_balance_sheet,
       CASE WHEN EXISTS (SELECT 1 FROM Fact_FinCF    x WHERE x.symbol = c.symbol) THEN 1 ELSE 0 END AS has_cash_flow,
       CASE WHEN EXISTS (SELECT 1 FROM Fact_Dividends x WHERE x.symbol = c.symbol) THEN 1 ELSE 0 END AS has_dividends
FROM Dim_Company c
ORDER BY has_prices, has_income_stmt, has_balance_sheet, has_cash_flow, c.symbol;
