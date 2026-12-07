"""01 - EGX stock list from TradingView search (TradeGlob).  -> data/egx_tickers.csv
Columns kept exactly as before: symbol, description, isin, currency, exchange.
The new list is MERGED with the previous file, so a symbol never disappears just because search missed it today."""
import string, pandas as pd
from tradeglob import TradeGlobFetcher
import common

fx = TradeGlobFetcher()
found = {}
# letters AND digits AND two-letter combos: single letters alone return a limited number of hits
queries = list(string.ascii_uppercase) + list(string.digits) + [a + b for a in string.ascii_uppercase for b in "AEIOU"]
for q in queries:
    try:
        res = fx.search_symbol(q, "EGX")
    except Exception as e:
        print("  search failed:", q, e); continue
    for it in res or []:
        if it.get("symbol") and it.get("type") == "stock":
            found[it["symbol"]] = dict(symbol=it["symbol"], description=it.get("description"), isin=it.get("isin"),
                                       currency=it.get("currency_code"), exchange=it.get("exchange"))
new = pd.DataFrame(found.values())
old = common.read("egx_tickers.csv")
if old is not None:
    gone = sorted(set(old.symbol) - set(new.symbol))
    if gone: print(f"  {len(gone)} symbols in the old file were not found today (kept): {gone[:15]}")
    new = pd.concat([new, old[~old.symbol.isin(new.symbol)]], ignore_index=True)
new = new.sort_values("symbol").reset_index(drop=True)
common.save(new, "egx_tickers.csv")
