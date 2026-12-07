"""07 - Technical consistency checks over everything collected. Does NOT change any data.
-> data/Collection_Check_Report.csv  (one line per check: OK / WARN / FAIL)  and  data/Company_Coverage_Matrix.csv
Checks: same companies across files, one currency, same date ranges, history cut-offs, Excel row limit, known unit issue."""
import numpy as np, pandas as pd, common

R = []
def add(check, status, detail=""): R.append(dict(check=check, status=status, detail=str(detail)[:600])); print(f"[{status}] {check}: {str(detail)[:150]}")

tk, ms = common.read("egx_tickers.csv"), common.read("EGX_Company_Master.csv")
pr, ix = common.read("EGX_Daily_Raw.csv"), common.read("EGX_Indices_Raw.csv")
dv = common.read("FoudaLens_EGX_Corporate_Actions.csv")
fin = {k: common.read(n) for k, n in [("IS", "Fact_Income_Statement.csv"), ("BS", "Fact_Balance_Sheet.csv"), ("CF", "Fact_Cash_Flow.csv")]}
for n, d in [("tickers", tk), ("master", ms), ("prices", pr), ("indices", ix), ("dividends", dv)] + list(fin.items()):
    if d is None: add(f"file present: {n}", "FAIL", "file not found in data/")

base = lambda s: s.astype(str).str.replace("EGX:", "", regex=False).str.replace(r"-EGP$", "", regex=True).str.strip()
U = {}
if ms is not None: U["master"] = set(base(ms.ticker))
if tk is not None: U["tickers"] = set(base(tk.symbol))
if pr is not None: U["prices"] = set(base(pr.symbol))
if dv is not None: U["dividends"] = set(base(dv.Symbol))
for k, d in fin.items():
    if d is not None: U["fin_" + k] = set(base(d.Symbol))
allsyms = set().union(*U.values()) if U else set()

# 1) same companies everywhere
for a in ("tickers", "prices", "dividends", "fin_IS", "fin_BS", "fin_CF"):
    if a in U and "master" in U:
        miss = sorted(U["master"] - U[a]); extra = sorted(U[a] - U["master"])
        add(f"companies: master vs {a}", "OK" if not miss and not extra else "WARN",
            f"{len(miss)} in master but not in {a}: {miss[:25]} | {len(extra)} in {a} but not in master: {extra[:25]}")
if all(k in U for k in ("fin_IS", "fin_BS", "fin_CF")):
    add("companies: IS = BS = CF", "OK" if U["fin_IS"] == U["fin_BS"] == U["fin_CF"] else "WARN",
        f"IS-only vs BS: {sorted(U['fin_IS']-U['fin_BS'])[:15]}, BS-only vs IS: {sorted(U['fin_BS']-U['fin_IS'])[:15]}, CF vs IS: {sorted(U['fin_CF']^U['fin_IS'])[:15]}")

# 2) one currency
if ms is not None: add("currency: master", "OK" if ms.currency.nunique() == 1 else "WARN", ms.currency.value_counts(dropna=False).to_dict()) 
if ms is not None and (ms.currency != "EGP").any():
    add("currency: non-EGP lines in master", "WARN", sorted(ms[ms.currency != "EGP"].ticker.astype(str)))
for k, d in fin.items():
    if d is not None and "Currency" in d: add(f"currency: financials {k}", "OK" if d.Currency.dropna().nunique() <= 1 else "WARN", d.Currency.value_counts(dropna=False).to_dict())
if dv is not None and "Currency" in dv: add("currency: dividends", "OK" if dv.Currency.dropna().nunique() <= 1 else "WARN", dv.Currency.value_counts(dropna=False).to_dict())

# 3) dates
cov = pd.DataFrame(index=sorted(allsyms)); cov.index.name = "ticker"
for n, s in U.items(): cov["in_" + n] = [int(t in s) for t in cov.index]
if pr is not None:
    pr["_t"] = base(pr.symbol); pr["_d"] = pd.to_datetime(pr.datetime).dt.normalize()
    g = pr.groupby("_t")._d.agg(["min", "max", "count"])
    cov["price_first"], cov["price_last"], cov["price_bars"] = g["min"].dt.date, g["max"].dt.date, g["count"]
    gmax = pr._d.max(); cap = 5000
    stale = g[g["max"] < gmax - pd.Timedelta(days=7)]; trunc = g[g["count"] >= cap]
    add("prices: common end date", "OK" if stale.empty else "WARN",
        f"latest date in data = {gmax.date()}; {len(stale)} tickers end >7 days earlier (suspended/delisted or failed download): {list(stale.index)[:30]}")
    add("prices: history cut at the 5000-bar limit", "OK" if trunc.empty else "WARN",
        f"{len(trunc)} tickers have >=5000 bars so older history may be missing: {list(trunc.index)[:20]}...")
    add("prices: 1-bar stubs", "OK" if (g['count'] > 1).all() else "WARN", list(g[g['count'] == 1].index)[:40])
    add("prices: duplicate (symbol,date)", "OK" if not pr.duplicated(["symbol", "datetime"]).any() else "FAIL", int(pr.duplicated(["symbol", "datetime"]).sum()))
    add("prices: Excel row limit", "OK" if len(pr) <= 1_048_576 else "WARN", f"{len(pr):,} rows (parts files are written when above 1,000,000)")
if ix is not None:
    ix["_d"] = pd.to_datetime(ix.datetime).dt.normalize(); gi = ix.groupby("index_code")._d.agg(["min", "max", "count"])
    add("indices: end dates", "OK" if gi["max"].nunique() == 1 else "WARN", {k: str(v.date()) for k, v in gi["max"].items()})
    add("indices: start dates (differ by index - use the latest start for comparisons)", "INFO", {k: str(v.date()) for k, v in gi["min"].items()})
    if pr is not None: add("indices vs prices: same last date", "OK" if gi["max"].max() == pr._d.max() else "WARN", f"indices {gi['max'].max().date()} vs prices {pr._d.max().date()}")
for k, d in fin.items():
    if d is None: continue
    d["_t"] = base(d.Symbol); e = pd.to_datetime(d["End Date"].astype(str).str[:10], errors="coerce")
    last = d.assign(_e=e).groupby("_t")._e.max(); cov["fin_last_" + k] = last.dt.date
    add(f"financials {k}: latest period per company", "INFO", f"min={last.min().date()} max={last.max().date()}; {int((last < last.max() - pd.Timedelta(days=550)).sum())} companies >18 months behind")
    add(f"financials {k}: companies with 0 rows", "OK" if not (U['master'] - U['fin_' + k]) else "WARN", sorted(U['master'] - U['fin_' + k])[:40] if 'master' in U else "")
if dv is not None:
    ok = dv[dv.Collection_Status == "OK"]; cov["dividend_rows"] = ok.assign(_t=base(ok.Symbol)).groupby("_t").size()
    add("dividends: collection status", "INFO", dv.Collection_Status.value_counts().to_dict())
    if "Coupon_Date_ISO" in dv: add("dividends: coupon date range", "INFO", f"{dv.Coupon_Date_ISO.min()} -> {dv.Coupon_Date_ISO.max()}")

# 4) known unit issue in the income statement
if fin["IS"] is not None and {"Normalized EBIT", "Operating Income"} <= set(fin["IS"].columns):
    d = fin["IS"]; x = (d["Normalized EBIT"].abs() / d["Operating Income"].abs()).replace([np.inf, -np.inf], np.nan).dropna()
    add("units: Normalized EBIT vs Operating Income", "WARN" if x.median() < 1e-3 else "OK",
        f"median ratio {x.median():.2e} (about 1e-6 means EBIT/Tax/Net Income/Net Interest Income are in MILLIONS while the rest is in units - fix in cleaning)")

pd.DataFrame(R).to_csv(common.path("Collection_Check_Report.csv"), index=False, encoding="utf-8-sig")
cov.reset_index().to_csv(common.path("Company_Coverage_Matrix.csv"), index=False, encoding="utf-8-sig")
print("\nsummary:", pd.DataFrame(R).status.value_counts().to_dict())
