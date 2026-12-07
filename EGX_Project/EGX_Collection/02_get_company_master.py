"""02 - Company master from the TradingView scanner API.  -> data/EGX_Company_Master.csv
Columns as before: ticker, name, description, sector, industry, country, exchange, currency (raw, no renaming)."""
import os, pandas as pd, common

URL = os.environ.get("EGX_SCANNER_URL", "https://scanner.tradingview.com/egypt/scan")
HDR = {"Content-Type": "application/json", "Origin": "https://www.tradingview.com", "Referer": "https://www.tradingview.com/"}
COLS = ["name", "description", "sector", "industry", "country", "exchange", "currency"]
rows, start, total = [], 0, None
while total is None or start < total:                       # paginate - the old script stopped at 500
    payload = {"filter": [{"left": "type", "operation": "equal", "right": "stock"},
                          {"left": "exchange", "operation": "equal", "right": "EGX"}],
               "options": {"lang": "en"}, "columns": COLS, "range": [start, start + 500]}
    r = common.http("POST", URL, json=payload, headers=HDR, timeout=30)
    r.raise_for_status()
    j = r.json(); total = j.get("totalCount", 0); batch = j.get("data", [])
    if not batch: break
    for it in batch:
        rows.append(dict(ticker=it["s"].replace("EGX:", ""), **dict(zip(COLS, it["d"]))))
    start += 500
print(f"  scanner totalCount={total}, rows={len(rows)}")
common.save(pd.DataFrame(rows).sort_values("ticker"), "EGX_Company_Master.csv")
