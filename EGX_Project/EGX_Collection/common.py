"""Shared helpers for the EGX collection scripts."""
import os, time, requests, pandas as pd

DATA = os.environ.get("EGX_DATA_DIR", "data")          # every script writes here
EXCEL_MAX_ROWS = 1_000_000                              # Excel hard limit is 1,048,576 rows per sheet
UA = {"User-Agent": "Mozilla/5.0"}


def path(name):
    os.makedirs(DATA, exist_ok=True)
    return os.path.join(DATA, name)


def read(name, **kw):
    p = path(name)
    return pd.read_csv(p, encoding="utf-8-sig", **kw) if os.path.exists(p) else None


def save(df, name):
    """Only EXACT duplicate rows are dropped. utf-8-sig so Excel opens it with correct characters."""
    n0 = len(df)
    df = df.drop_duplicates()
    df.to_csv(path(name), index=False, encoding="utf-8-sig")
    print(f"  saved {name}: {len(df):,} rows" + (f" ({n0-len(df):,} exact-duplicate rows dropped)" if n0 != len(df) else ""))
    return df


def save_excel_parts(df, name, key):
    """If a file has more rows than one Excel sheet can hold, ALSO write parts that each fit (never splitting one `key`)."""
    if len(df) <= EXCEL_MAX_ROWS:
        return
    stem = name.rsplit(".", 1)[0]
    part, rows, buf = 1, 0, []
    for _, g in df.groupby(key, sort=True):
        if rows + len(g) > EXCEL_MAX_ROWS and buf:
            pd.concat(buf).to_csv(path(f"{stem}_part{part}.csv"), index=False, encoding="utf-8-sig"); part += 1; rows, buf = 0, []
        buf.append(g); rows += len(g)
    if buf:
        pd.concat(buf).to_csv(path(f"{stem}_part{part}.csv"), index=False, encoding="utf-8-sig")
    print(f"  {name} has {len(df):,} rows (> Excel limit) -> also wrote {part} Excel-sized parts ({stem}_partN.csv)")


def http(method, url, retries=4, backoff=4, timeout=60, headers=None, **kw):
    """requests with retry on network errors / 429 / 5xx. Returns Response or raises the last error."""
    last = None
    for i in range(retries):
        try:
            r = requests.request(method, url, timeout=timeout, headers={**UA, **(headers or {})}, **kw)
            if r.status_code not in (429, 500, 502, 503, 504):
                return r
            last = RuntimeError(f"HTTP {r.status_code}")
        except Exception as e:
            last = e
        time.sleep(backoff * (i + 1))
    raise last
