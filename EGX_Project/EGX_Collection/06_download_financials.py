"""06 (fast) - Income statement, balance sheet, cash flow per company (Leviathan API).
-> data/Fact_Income_Statement.csv, Fact_Balance_Sheet.csv, Fact_Cash_Flow.csv, Financial_Statement_Errors.csv
Raw columns exactly as the API gives them (Symbol first). Nothing is cleaned here.

FAST:  * several requests run at the same time (EGX_FIN_WORKERS, default 8)
       * tickers that are known to have NO statements are not requested (suspended stubs, ISIN-only codes, fund/SPAC/preferred)
       * short timeout and only 2 tries per request
       * every answer is cached in data/_fin_cache/ -> a re-run only asks for what is missing (use --refresh to re-download all)
If the free host answers with many errors, lower the workers:  set EGX_FIN_WORKERS=3"""
import os, re, sys, json, time, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import common

BASE = os.environ.get("EGX_FIN_URL", "https://leviathan-uchb.onrender.com/api/v1/financials")
WORKERS = int(os.environ.get("EGX_FIN_WORKERS", "8"))
REFRESH = "--refresh" in sys.argv
EP = {"IS": ("income-statement", "incomeStatement", "Fact_Income_Statement.csv"),
      "BS": ("balance-sheets", "balanceSheets", "Fact_Balance_Sheet.csv"),
      "CF": ("cash-flow", "cashFlow", "Fact_Cash_Flow.csv")}
CACHE = common.path("_fin_cache"); os.makedirs(CACHE, exist_ok=True)

# no statements exist for these (found in the first full run): suspended / single-bar stubs, funds, SPAC, preferred, rights
SKIP = set("""ACFR ALXD ANCC CID DCCC EEP EFAC EGOTH EGWA ELAB ENPI GEOS HDST KNGC MITR MLIC MMHC NFCI NMIN PMSC POCO SIEG SINA YAYT
CCAPP EGREF GROV OCAP""".split())
is_isin = lambda s: re.fullmatch(r"EGS\w{9}", s) is not None

ms, tk = common.read("EGX_Company_Master.csv"), common.read("egx_tickers.csv")
cands = {}                       # bare symbol -> spellings to try (bare first, then the master's raw spelling)
if ms is not None:
    for t in ms.ticker.dropna().astype(str).str.replace("EGX:", "", regex=False).str.strip():
        b = t[:-4] if t.endswith("-EGP") else t
        cands.setdefault(b, [b])
        if t != b and t not in cands[b]: cands[b].append(t)
if tk is not None:
    for t in tk.symbol.dropna(): cands.setdefault(t, [t])
syms = sorted(s for s in cands if s not in SKIP and not is_isin(s))
print(f"  {len(syms)} companies to ask ({len(cands) - len(syms)} skipped as known no-data), {WORKERS} at a time")

try:                             # wake the server (free hosting sleeps)
    common.http("GET", BASE.rsplit("/api", 1)[0] + "/", timeout=60, retries=1)
except Exception:
    pass


def ask(task):
    sym, k = task
    ep, key, _ = EP[k]
    f = os.path.join(CACHE, f"{sym}__{ep}.json")
    if not REFRESH and os.path.exists(f):
        return task, json.load(open(f)), None
    err = None
    for alt in cands[sym]:
        try:
            r = common.http("GET", f"{BASE}/{ep}", params={"exchange": "EGX", "symbol": alt}, timeout=30, retries=2, backoff=2)
        except Exception as e:
            err = str(e)[:80]; continue
        if r.status_code != 200:
            err = f"HTTP {r.status_code}"; continue
        recs = (r.json().get("response", {}) or {}).get(key, []) or []
        if recs:
            json.dump(recs, open(f, "w")); return task, recs, None
        err = "empty"
    if err == "empty":
        json.dump([], open(f, "w")); err = None      # confirmed empty: do not ask again
    return task, [], err


tasks = [(s, k) for s in syms for k in EP]
out, errors, t0 = {k: [] for k in EP}, [], time.time()
with ThreadPoolExecutor(max_workers=WORKERS) as ex:
    for n, ((s, k), recs, err) in enumerate(ex.map(ask, tasks), 1):      # results come back in task order
        for rec in recs:
            row = pd.json_normalize(rec, sep="_"); row.insert(0, "Symbol", s); out[k].append(row)
        if err: errors.append(dict(Symbol=s, Statement=k, Error=err))
        if n % 60 == 0 or n == len(tasks):
            print(f"  [{n}/{len(tasks)}] {s} - {time.time() - t0:.0f}s", flush=True)

for k, (_, _, name) in EP.items():
    if out[k]: common.save(pd.concat(out[k], ignore_index=True), name)
    else: print(f"  {name}: NO DATA")
pd.DataFrame(errors, columns=["Symbol", "Statement", "Error"]).to_csv(common.path("Financial_Statement_Errors.csv"), index=False, encoding="utf-8-sig")
print(f"  {len(errors)} (symbol,statement) errors -> Financial_Statement_Errors.csv (just re-run to retry only those)")
