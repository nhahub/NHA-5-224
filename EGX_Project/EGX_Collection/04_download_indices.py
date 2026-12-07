"""04 - EGX30 / EGX70 EWI / EGX100 EWI daily.  -> data/EGX_Indices_Raw.csv  (merged with the previous file)
Columns: datetime, symbol, open, high, low, close, volume, index_code, tv_symbol."""
import os, time, pandas as pd
from tradeglob import TradeGlobFetcher
import common

RAW = "EGX_Indices_Raw.csv"
IDX = {"EGX30": "EGX30", "EGX70_EWI": "EGX70EWI", "EGX100_EWI": "EGX100EWI"}     # code -> TradingView symbol (verified)
fx, new = TradeGlobFetcher(), []
for code, sym in IDX.items():
    got = None
    for n in (10000, 5000):
        for _ in range(3):
            try:
                d = fx.get_ohlcv(sym, "EGX", "Daily", n_bars=n)
                if d is not None and len(d): got = d.reset_index(); break
            except Exception as e: time.sleep(2)
        if got is not None: break
    if got is None: print(f"  {code}: FAILED"); continue
    got["index_code"], got["tv_symbol"] = code, sym
    if "symbol" not in got.columns: got["symbol"] = f"EGX:{sym}"
    new.append(got); print(f"  {code}: {len(got):,} bars {got.datetime.min()} -> {got.datetime.max()}")
if not new: raise SystemExit("no index data downloaded")
allx = pd.concat(new, ignore_index=True)
old = common.read(RAW)
if old is not None: allx = pd.concat([old, allx], ignore_index=True)
allx["datetime"] = pd.to_datetime(allx["datetime"])
allx = allx.drop_duplicates(["index_code", "datetime"], keep="last").sort_values(["index_code", "datetime"])
allx["datetime"] = allx["datetime"].dt.strftime("%Y-%m-%d %H:%M:%S")
common.save(allx, RAW)
