USE EGX_DB;
GO

DELETE FROM dbo.Fact_FinCF;
DELETE FROM dbo.Fact_FinIS;
DELETE FROM dbo.Fact_FinBS;
DELETE FROM dbo.Fact_Dividends;
DELETE FROM dbo.Fact_Macro;
DELETE FROM dbo.Fact_Indices;
DELETE FROM dbo.Fact_Prices;
DELETE FROM dbo.Dim_Macro;
DELETE FROM dbo.Dim_Index;
DELETE FROM dbo.Dim_Date;
DELETE FROM dbo.Dim_Company;
GO

DECLARE @Folder NVARCHAR(400) =
N'C:\Users\janae\Music\EGX_Project\final Data\';
DECLARE @sql NVARCHAR(MAX);
DECLARE @map TABLE (id INT IDENTITY(1,1),
    t NVARCHAR(50),
    f NVARCHAR(50));
INSERT @map
    (t, f)
VALUES
    ('Dim_Company', 'Dim_Company'),
    ('Dim_Date', 'Dim_Date'),
    ('Dim_Index', 'Dim_Index'),
    ('Dim_Macro', 'Dim_Macro'),
    ('Fact_Prices', 'Prices'),
    ('Fact_Indices', 'Indices'),
    ('Fact_Macro', 'Fact_Macro'),
    ('Fact_Dividends', 'Dividends'),
    ('Fact_FinBS', 'Fin_BS'),
    ('Fact_FinCF', 'Fin_CF'),
    ('Fact_FinIS', 'Fin_IS');

DECLARE @t NVARCHAR(50), @f NVARCHAR(50);
DECLARE c CURSOR LOCAL FAST_FORWARD FOR SELECT t, f
FROM @map
ORDER BY id;
OPEN c;
FETCH NEXT FROM c INTO @t, @f;
WHILE @@FETCH_STATUS = 0
BEGIN
    SET @sql = N'BULK INSERT dbo.' + QUOTENAME(@t) + N' FROM ''' + @Folder + @f + N'.csv'''
             + N' WITH (FORMAT=''CSV'', FIRSTROW=2, FIELDTERMINATOR='','', ROWTERMINATOR=''0x0a'','
             + N' CODEPAGE=''65001'', KEEPNULLS, CHECK_CONSTRAINTS, TABLOCK);';
    BEGIN TRY
        EXEC sp_executesql @sql;
    END TRY
    BEGIN CATCH
        DECLARE @msg NVARCHAR(2000) = N'LOAD FAILED for ' + @t + N' | file: ' + @Folder + @f + N'.csv | ' + ERROR_MESSAGE();
        CLOSE c; DEALLOCATE c;
        RAISERROR(@msg, 16, 1);
        RETURN;
    END CATCH
    FETCH NEXT FROM c INTO @t, @f;
END
CLOSE c;
DEALLOCATE c;
GO

SELECT
    x.t AS table_name,
    x.n AS row_count,
    CASE
        WHEN e.expected IS NULL THEN 'n/a'
        WHEN x.n = e.expected THEN 'OK'
        ELSE 'CHECK'
    END AS status
FROM (
    SELECT 'Dim_Company' AS t, COUNT(*) AS n FROM dbo.Dim_Company
    UNION ALL
    SELECT 'Dim_Date', COUNT(*) FROM dbo.Dim_Date
    UNION ALL
    SELECT 'Dim_Index', COUNT(*) FROM dbo.Dim_Index
    UNION ALL
    SELECT 'Dim_Macro', COUNT(*) FROM dbo.Dim_Macro
    UNION ALL
    SELECT 'Fact_Prices', COUNT(*) FROM dbo.Fact_Prices
    UNION ALL
    SELECT 'Fact_Indices', COUNT(*) FROM dbo.Fact_Indices
    UNION ALL
    SELECT 'Fact_Macro', COUNT(*) FROM dbo.Fact_Macro
    UNION ALL
    SELECT 'Fact_Dividends', COUNT(*) FROM dbo.Fact_Dividends
    UNION ALL
    SELECT 'Fact_FinBS', COUNT(*) FROM dbo.Fact_FinBS
    UNION ALL
    SELECT 'Fact_FinIS', COUNT(*) FROM dbo.Fact_FinIS
    UNION ALL
    SELECT 'Fact_FinCF', COUNT(*) FROM dbo.Fact_FinCF
) x
LEFT JOIN (
    VALUES
        ('Dim_Company', 194),
        ('Dim_Date', 2861),
        ('Fact_Prices', 365123),
        ('Fact_Indices', 5363),
        ('Fact_Macro', 8429),
        ('Fact_Dividends', 677),
        ('Fact_FinBS', 5721),
        ('Fact_FinIS', 5699),
        ('Fact_FinCF', 5647)
) e(t, expected)
ON e.t = x.t
ORDER BY x.t;
GO
