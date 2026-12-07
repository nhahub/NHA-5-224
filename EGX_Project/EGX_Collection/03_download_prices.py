"""03 - Daily OHLCV for every company, TradingView via TradeGlob.  -> data/EGX_Daily_Raw.csv
Columns as before: datetime, symbol ("EGX:XXXX"), open, high, low, close, volume.

Why it is incremental: TradingView only serves the last N bars (5000 ~ 20 years). Each run is MERGED into the existing
data/EGX_Daily_Raw.csv, so old history is never lost. FIRST RUN: copy your existing prices file (the .csv or
compressed_data.csv.gz you already have) to data/EGX_Daily_Raw.csv(.gz) - it is used as the starting archive.
Universe = tickers file UNION company master, so no company is skipped just because one list missed it."""
import os, re, sys, time, pandas as pd
from tradeglob import TradeGlobFetcher
import common

BIG, SAFE = 10000, 5000          # try BIG bars first (older history); fall back to SAFE
RAW = "EGX_Daily_Raw.csv"
fx = TradeGlobFetcher()

tk, ms = common.read("egx_tickers.csv"), common.read("EGX_Company_Master.csv")
syms = set()
if tk is not None: syms |= set(tk.symbol.dropna())
if ms is not None: syms |= set(ms.ticker.dropna().astype(str).str.replace("EGX:", "", regex=False).str.replace(r"-EGP$", "", regex=True))
# master rows whose "ticker" is really an ISIN (EGS........) are not tradable symbols -> TradingView has no data and every
# attempt costs ~80 s. They are listed in Skipped_ISIN_Tickers.csv instead of being requested.
isin_like = sorted(x for x in syms if re.fullmatch(r"EGS\w{9}", x))
syms = sorted(x for x in syms if x not in isin_like)
pd.DataFrame({"symbol": isin_like}).to_csv(common.path("Skipped_ISIN_Tickers.csv"), index=False)
if isin_like: print(f"  skipped {len(isin_like)} ISIN-only master tickers (see Skipped_ISIN_Tickers.csv)")
if not syms: sys.exit("Run 01 and 02 first (no ticker list found).")

arch = None
for cand in (RAW, RAW + ".gz"):
    if os.path.exists(common.path(cand)):
        arch = pd.read_csv(common.path(cand)); print(f"  archive: {cand} ({len(arch):,} rows)"); break

# tickers that already had <=1 bar in the archive (suspended/delisted/no data): only ONE attempt, no second pass.
# Every failed attempt costs ~80 s (TradeGlob's own timeout), so retrying these 6 times wasted hours.
# suspended/delisted tickers that only ever returned a single bar in your first download
stubs = set(['ACFR', 'ALXD', 'ANCC', 'CID', 'DCCC', 'EEP', 'EFAC', 'EGOTH', 'EGS65101C015', 'EGS72L31C011', 'EGS73M81C012', 'EGWA', 'ELAB', 'ENPI', 'GEOS', 'GROV', 'HDST', 'KNGC', 'MITR', 'MLIC', 'MMHC', 'NFCI', 'NMIN', 'OCAP', 'PMSC', 'POCO', 'SIEG', 'SINA', 'YAYT'])
if arch is not None:
    cnt = arch.assign(t=arch.symbol.astype(str).str.replace("EGX:", "", regex=False)).groupby("t").size()
    stubs |= set(cnt[cnt <= 1].index)
    print(f"  {len(stubs)} known no-data/stub tickers: one quick attempt only")

def fetch(s, tries=(BIG, SAFE)):
    for n in tries:                       # BIG bars first (older history); if nothing comes back try SAFE once
        try:
            d = fx.get_ohlcv(s, "EGX", "Daily", n_bars=n)
            if d is not None and len(d): return d.reset_index()
        except Exception:
            pass
    return None

def take(s, d):
    if "symbol" not in d.columns: d["symbol"] = f"EGX:{s}"
    return d[[c for c in ["datetime", "symbol", "open", "high", "low", "close", "volume"] if c in d.columns]]

new, failed = [], []
for i, s in enumerate(syms, 1):
    d = fetch(s, (SAFE,) if s in stubs else (BIG, SAFE))
    if d is None: failed.append(s); print(f"[{i}/{len(syms)}] {s} no data"); continue
    d = take(s, d); new.append(d)
    print(f"[{i}/{len(syms)}] {s} {len(d):,} bars {d.datetime.min()} -> {d.datetime.max()}"); time.sleep(1)

# one more pass for failures that are NOT known stubs (a dropped connection on a good ticker)
retry = [s for s in failed if s not in stubs]
if retry:
    print(f"\nsecond pass for {len(retry)} tickers that failed but are not known stubs")
    for s in retry:
        d = fetch(s, (SAFE,))
        if d is not None: new.append(take(s, d)); failed.remove(s); print(f"  {s} recovered")
        time.sleep(1)

allx = pd.concat(([arch] if arch is not None else []) + new, ignore_index=True)
allx["datetime"] = pd.to_datetime(allx["datetime"])
# keep="last": newest download wins (TradingView back-adjusts old prices after splits/bonus shares)
allx = allx.drop_duplicates(["symbol", "datetime"], keep="last").sort_values(["symbol", "datetime"]).reset_index(drop=True)
allx["datetime"] = allx["datetime"].dt.strftime("%Y-%m-%d %H:%M:%S")
common.save(allx, RAW)
common.save_excel_parts(allx, RAW, "symbol")
pd.DataFrame({"symbol": failed}).to_csv(common.path("EGX_Failed_Tickers.csv"), index=False)
print(f"  done: {allx.symbol.nunique()} symbols, last date {allx.datetime.max()}, {len(failed)} failed (EGX_Failed_Tickers.csv)")
