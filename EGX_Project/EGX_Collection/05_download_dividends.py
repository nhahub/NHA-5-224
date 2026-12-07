"""05 - Dividends / corporate actions from FoudaLens (one page per company).  -> data/FoudaLens_EGX_Corporate_Actions.csv
Raw columns as in your file: Symbol, Table_Number, Row_Number, Original_Text, Event_Type, Source_URL, Collection_Status,
Year, Coupon date, Per share.  Added (Excel-ready): Payment_Date, Coupon_Date_ISO, Payment_Date_ISO, Amount (number), Currency.
NOTE: the site now labels the date column 'Ex-Date' (older versions 'Coupon date'); it is stored in 'Coupon date' to keep your schema.
Year = the site's 'Fiscal year' column (often empty). Amounts are NOT split-adjusted.

The dividend table can be (a) plain HTML, (b) JSON embedded in the page, or (c) built by JavaScript after the page loads.
The script tries a, b, c in that order. For (c) it needs a real browser:   pip install playwright  &&  playwright install chromium
It probes one dividend-paying company first and then uses the cheapest method that works for all companies."""
import os, re, io, json, time, pandas as pd
from bs4 import BeautifulSoup
import common

URL = os.environ.get("EGX_FOUDA_URL", "https://foudalens.com/en/stock/{sym}.CA")
PROBE = os.environ.get("EGX_FOUDA_PROBE", "EXPA")       # a company known to have dividends in your old file
COLS = ["Symbol", "Table_Number", "Row_Number", "Original_Text", "Event_Type", "Source_URL", "Collection_Status", "Year", "Coupon date", "Per share", "Payment_Date"]


def _col(cols, *keys):
    for c in cols:
        if any(k in c.lower() for k in keys): return c
    return None


def rows_from_tables(html):
    """Dividend table = any table with a 'Per share' column. The site now labels the date column 'Ex-Date' (older versions: 'Coupon date')."""
    soup, out = BeautifulSoup(html, "lxml"), []
    for t, tbl in enumerate(soup.find_all("table"), 1):
        try: df = pd.read_html(io.StringIO(str(tbl)))[0]
        except Exception: continue
        cols = [str(c) for c in df.columns]
        share, date = _col(cols, "per share"), _col(cols, "ex-date", "ex date", "coupon")
        if not share or not date: continue
        pay, year = _col(cols, "payment"), _col(cols, "fiscal", "year")
        h = tbl.find_previous(["h1", "h2", "h3", "h4"])
        ev = h.get_text(" ", strip=True) if h else "Other"
        for j, rec in enumerate(df.to_dict("records"), 1):
            d = {str(k): v for k, v in rec.items()}
            out.append(dict(Table_Number=t, Row_Number=j, Original_Text=" | ".join(str(v) for v in d.values()), Event_Type=ev,
                            Year=d.get(year) if year else None, **{"Coupon date": d.get(date), "Per share": d.get(share)},
                            Payment_Date=d.get(pay) if pay else None))
    return out


def rows_from_json(html):
    """Find lists of objects that look like dividend rows (a key containing 'coupon') inside any <script> JSON / flight data."""
    soup, found = BeautifulSoup(html, "lxml"), []
    blobs = [s.string or s.get_text() for s in soup.find_all("script")]
    cands = []
    for b in blobs:
        b = (b or "").strip()
        if not b or "oupon" not in b: continue
        try: cands.append(json.loads(b))
        except Exception:
            for m in re.finditer(r'(\[\{[^<]*?"[^"]*[Cc]oupon[^"]*"[^<]*?\}\])', b.replace('\\"', '"')):
                try: cands.append(json.loads(m.group(1)))
                except Exception: pass
    def walk(x):
        if isinstance(x, list):
            if x and all(isinstance(i, dict) for i in x) and any("coupon" in k.lower() for i in x for k in i): found.append(x)
            for i in x: walk(i)
        elif isinstance(x, dict):
            for v in x.values(): walk(v)
    for c in cands: walk(c)
    out = []
    for t, lst in enumerate(found, 1):
        for j, d in enumerate(lst, 1):
            g = lambda *keys: next((v for k, v in d.items() if any(x in k.lower() for x in keys)), None)
            share = g("share", "amount", "dividend")
            cur = g("currency")
            out.append(dict(Table_Number=t, Row_Number=j, Original_Text=" | ".join(str(v) for v in d.values()), Event_Type="Other",
                            Year=g("year"), **{"Coupon date": g("coupon"), "Per share": f"{share} {cur}" if cur and share is not None and str(cur) not in str(share) else share}))
    return out


class Browser:
    def __init__(self):
        from playwright.sync_api import sync_playwright
        self.p = sync_playwright().start(); self.b = self.p.chromium.launch(); self.pg = self.b.new_page()
    def html(self, url):
        resp = self.pg.goto(url, wait_until="networkidle", timeout=60000)
        status = resp.status if resp else 0
        try: self.pg.wait_for_selector("table", timeout=8000)
        except Exception: pass
        return status, self.pg.content()
    def close(self):
        self.b.close(); self.p.stop()


def static_get(url):
    r = common.http("GET", url, timeout=30, retries=3)
    r.encoding = "utf-8"
    return r.status_code, r.text


ms, tk = common.read("EGX_Company_Master.csv"), common.read("egx_tickers.csv")
syms = set()
if ms is not None: syms |= set(ms.ticker.dropna().astype(str).str.replace("EGX:", "", regex=False).str.replace(r"-EGP$", "", regex=True))
if tk is not None: syms |= set(tk.symbol.dropna())
syms = sorted(x for x in syms if not re.fullmatch(r"EGS\w{9}", x))

# ---- probe: which method works on a company that certainly has dividends?
browser, method = None, None
try:
    st, html = static_get(URL.format(sym=PROBE))
    if st == 200 and (rows_from_tables(html) or rows_from_json(html)): method = "static"
except Exception: pass
if method is None:
    try:
        browser = Browser(); st, html = browser.html(URL.format(sym=PROBE))
        method = "browser" if (st == 200 and (rows_from_tables(html) or rows_from_json(html))) else None
    except Exception as e:
        print("  browser not available:", str(e)[:120])
if method is None:
    print(f"\n!! Could not find dividend rows on the {PROBE} page by any method.\n"
          "   Run  python 05b_inspect_fouda_page.py  and send me data/fouda_probe_*.html (or tell me what you see on the page).")
    raise SystemExit(1)
print(f"  method that works: {method}")

rows = []
for i, s in enumerate(syms, 1):
    url = URL.format(sym=s)
    try:
        st, html = static_get(url) if method == "static" else browser.html(url)
    except Exception as e:
        rows.append(dict(Symbol=s, Source_URL=url, Collection_Status=f"ERROR {str(e)[:60]}")); print(f"[{i}/{len(syms)}] {s} ERROR"); continue
    if st != 200:
        rows.append(dict(Symbol=s, Source_URL=url, Collection_Status=f"HTTP_{st}")); print(f"[{i}/{len(syms)}] {s} HTTP {st}"); continue
    got = rows_from_tables(html) or rows_from_json(html)
    for g in got: rows.append(dict(Symbol=s, Source_URL=url, Collection_Status="OK", **g))
    if not got: rows.append(dict(Symbol=s, Source_URL=url, Collection_Status="PAGE_OK_NO_STRUCTURED_TABLE"))
    print(f"[{i}/{len(syms)}] {s}: {len(got)} rows"); time.sleep(0.3 if method == "static" else 0.2)
if browser: browser.close()

df = pd.DataFrame(rows)
df = df.replace({"—": None, "–": None, "-": None, "": None})          # the site shows a dash for empty cells
for c in COLS:
    if c not in df: df[c] = None
df = df[COLS]
_d = lambda c: pd.to_datetime(df[c], errors="coerce", format="mixed")
df["Coupon_Date_ISO"] = _d("Coupon date").dt.strftime("%Y-%m-%d")      # = the site's "Ex-Date" column
df["Payment_Date_ISO"] = _d("Payment_Date").dt.strftime("%Y-%m-%d")
# the site's "Fiscal year" is mostly empty; fall back to the ex-date year so Year is never blank (as in your old file)
df["Year"] = df["Year"].fillna(_d("Coupon date").dt.year)
df["Year"] = pd.to_numeric(df["Year"], errors="coerce").astype("Int64")
ps = df["Per share"].astype(str)
df["Amount"] = pd.to_numeric(ps.str.extract(r"(-?[\d.,]+)")[0].str.replace(",", "", regex=False), errors="coerce")
df["Currency"] = ps.str.extract(r"\b([A-Za-z]{3})\b")[0].str.upper()
common.save(df, "FoudaLens_EGX_Corporate_Actions.csv")
print("  status counts:", df.Collection_Status.value_counts().to_dict())
