"""08 - Macro-economic + global-market indicators (v2: Yahoo windows, TradeGlob with hard timeout, scope 2010+).

Outputs (through common.py):
  data/Fact_Macro.csv
  data/Dim_Macro_Indicator.csv
  data/Macro_Collection_Report.csv

Important:
- TradeGlob/TradingView calls run in a thread with a hard timeout (TV_TIMEOUT) so a hang cannot freeze the run.
- Other sources use bounded HTTP timeouts and the script moves on when a source fails.
- A checkpoint is saved after EVERY indicator. A single Ctrl+C is also handled and
  saves everything collected before the interruption.
- Missing monthly Egyptian series can be supplied through data/macro_manual/*.csv.

Run from the project folder:
  py 08_download_macro.py
Requires the project's existing common.py file.
"""

import os
import io
import glob
import time
from urllib.parse import quote

import numpy as np
import pandas as pd
import common

# ---------------------------- settings ---------------------------------------
TODAY = pd.Timestamp.today().normalize()
START = pd.Timestamp("2010-01-01")   # project scope starts in 2010
HTTP_TIMEOUT = 20  # seconds per HTTP request
ENABLE_TRADEGLOB = True   # every TradeGlob call now has a hard timeout (TV_TIMEOUT) and is abandoned if it hangs
TV_TIMEOUT = 40           # seconds per TradeGlob call
TV_MAX_CONSECUTIVE_FAILS = 4  # after this many failures in a row TradingView is skipped for the rest of the run
_tv_fails = [0]

LAG = {"D": 0, "M": 15, "Q": 75, "A": 200}
MAXAGE = {"D": 10, "M": 100, "Q": 220, "A": 1100}
MINROWS = {"D": 500, "M": 24, "Q": 8, "A": 8}

WB = lambda code: ("wb", code)
FR = lambda code: ("fred", code)
YH = lambda code: ("yahoo", code)
TV = lambda symbol, exchange="ECONOMICS": ("tv", (symbol, exchange))

# code, name, category, unit, frequency, sources, low, high, step-function-rate
IND = [
    ("USD_EGP", "US dollar in Egyptian pounds", "FX", "EGP per USD", "D", [TV("USDEGP", "FX_IDC"), YH("EGP=X")], 0.5, 200, False),
    ("BRENT", "Brent crude oil", "Global", "USD/barrel", "D", [TV("UKOIL", "TVC"), TV("UKOIL", "OANDA"), TV("BCOUSD", "OANDA"), TV("BRN1!", "ICEEUR"), TV("BZ1!", "NYMEX"), YH("BZ=F"), FR("DCOILBRENTEU")], 0, 250, False),
    ("GOLD", "Gold futures", "Global", "USD/oz", "D", [TV("GOLD", "TVC"), TV("XAUUSD", "OANDA"), TV("XAUUSD", "FX_IDC"), TV("GC1!", "COMEX"), YH("GC=F")], 200, 10000, False),
    ("SP500", "S&P 500", "Global", "index", "D", [TV("SPX", "SP"), TV("SPX", "TVC"), TV("US500", "OANDA"), TV("SPY", "AMEX"), YH("^GSPC"), FR("SP500")], 100, 100000, False),
    ("EG_INFLATION_HEADLINE_YOY", "Egypt headline inflation (YoY)", "Egypt", "%", "M", [TV("EGIRYY"), FR("CPALTT01EGM659N")], -5, 100, False),
    ("EG_INFLATION_CORE_YOY", "Egypt core inflation (YoY)", "Egypt", "%", "M", [TV("EGCCIR"), TV("EGCORECPIYY")], -5, 100, False),
    ("EG_POLICY_RATE_DEPOSIT", "CBE overnight deposit rate", "Egypt", "%", "M", [TV("EGINTR"), FR("INTDSREGM193N")], 0, 60, True),
    ("EG_POLICY_RATE_LENDING", "CBE overnight lending rate", "Egypt", "%", "M", [], 0, 60, True),
    ("EG_GDP_GROWTH_YOY_Q", "Egypt real GDP growth (YoY, quarterly)", "Egypt", "%", "Q", [TV("EGGDPYY")], -20, 30, False),
    ("EG_CPI_INFLATION_ANNUAL", "Egypt CPI inflation (annual average)", "Egypt", "%", "A", [WB("FP.CPI.TOTL.ZG")], -5, 100, False),
    ("EG_GDP_GROWTH_ANNUAL", "Egypt real GDP growth (annual)", "Egypt", "%", "A", [WB("NY.GDP.MKTP.KD.ZG")], -20, 30, False),
    ("EG_GDP_CURRENT_USD", "Egypt GDP, current USD", "Egypt", "USD", "A", [WB("NY.GDP.MKTP.CD")], 1e9, 1e13, False),
    ("EG_OFFICIAL_FX_ANNUAL", "Official exchange rate, annual average", "Egypt", "EGP per USD", "A", [WB("PA.NUS.FCRF")], 0.1, 200, False),
    ("EG_LENDING_RATE_ANNUAL", "Bank lending rate, annual", "Egypt", "%", "A", [WB("FR.INR.LEND")], 0, 60, False),
    ("EG_DEPOSIT_RATE_ANNUAL", "Bank deposit rate, annual", "Egypt", "%", "A", [WB("FR.INR.DPST")], 0, 60, False),
    ("EG_REAL_INTEREST_ANNUAL", "Real interest rate, annual", "Egypt", "%", "A", [WB("FR.INR.RINR")], -50, 50, False),
    ("EG_BROAD_MONEY_GROWTH_ANNUAL", "Broad money growth, annual", "Egypt", "%", "A", [WB("FM.LBL.BMNY.ZG")], -20, 100, False),
    ("EG_UNEMPLOYMENT_ANNUAL", "Unemployment rate, annual", "Egypt", "%", "A", [WB("SL.UEM.TOTL.ZS")], 0, 40, False),
    ("EG_FDI_PCT_GDP_ANNUAL", "Foreign direct investment, % of GDP", "Egypt", "% of GDP", "A", [WB("BX.KLT.DINV.WD.GD.ZS")], -5, 30, False),
    ("EG_CURRENT_ACCOUNT_PCT_GDP_ANNUAL", "Current account balance, % of GDP", "Egypt", "% of GDP", "A", [WB("BN.CAB.XOKA.GD.ZS")], -30, 30, False),
]
META = {row[0]: row for row in IND}

# ---------------------------- source fetchers --------------------------------
def need_ok(response):
    if response.status_code != 200:
        raise RuntimeError(f"HTTP {response.status_code}")
    return response


def f_wb(code, freq):
    url = f"https://api.worldbank.org/v2/country/EGY/indicator/{code}"
    response = need_ok(common.http(
        "GET", url,
        params={"format": "json", "per_page": 20000, "date": f"1990:{TODAY.year}"},
        timeout=HTTP_TIMEOUT,
    ))
    payload = response.json()
    if not (isinstance(payload, list) and len(payload) > 1 and payload[1]):
        raise ValueError("empty / invalid World Bank response")
    rows = [
        (f"{item['date']}-12-31", item["value"])
        for item in payload[1]
        if item.get("value") is not None and str(item.get("date", "")).isdigit()
    ]
    return pd.DataFrame(rows, columns=["date", "value"])


def f_fred(series_id, freq):
    response = need_ok(common.http(
        "GET", "https://fred.stlouisfed.org/graph/fredgraph.csv",
        params={"id": series_id}, timeout=HTTP_TIMEOUT,
    ))
    if "<html" in response.text[:500].lower():
        raise ValueError("FRED returned HTML instead of CSV")
    data = pd.read_csv(io.StringIO(response.text))
    if data.shape[1] < 2:
        raise ValueError("unexpected FRED CSV format")
    return pd.DataFrame({
        "date": data.iloc[:, 0],
        "value": pd.to_numeric(data.iloc[:, 1], errors="coerce"),
    })


def _yahoo_window(encoded_symbol, p1, p2):
    last_error = None
    for host in ("query1", "query2"):
        try:
            response = common.http(
                "GET",
                f"https://{host}.finance.yahoo.com/v8/finance/chart/{encoded_symbol}",
                params={"period1": p1, "period2": p2, "interval": "1d", "events": "history"},
                timeout=HTTP_TIMEOUT,
            )
            need_ok(response)
            payload = response.json().get("chart", {})
            if payload.get("error") or not payload.get("result"):
                return pd.DataFrame(columns=["date", "value"])   # empty window (symbol did not exist yet)
            result = payload["result"][0]
            timestamps = result.get("timestamp") or []
            closes = (result.get("indicators", {}).get("quote", [{}])[0].get("close")) or []
            if not timestamps or not closes:
                return pd.DataFrame(columns=["date", "value"])
            return pd.DataFrame({
                "date": pd.to_datetime(timestamps, unit="s", utc=True).tz_localize(None),
                "value": pd.to_numeric(pd.Series(closes), errors="coerce"),
            })
        except Exception as exc:
            last_error = exc
            time.sleep(0.5)
    raise RuntimeError(f"Yahoo window failed: {str(last_error)[:100]}")


def f_yahoo(symbol, freq):
    """Daily closes. Asked in 4-year windows with explicit period1/period2: a single 'range=max' request
    was seen returning coarse (monthly-like) bars, which is why only ~150-300 rows came back before."""
    encoded_symbol = quote(symbol, safe="")
    frames, y = [], START.year
    while y <= TODAY.year:
        p1 = int(pd.Timestamp(year=y, month=1, day=1, tz="UTC").timestamp())
        p2 = int(pd.Timestamp(year=min(y + 4, TODAY.year + 1), month=1, day=1, tz="UTC").timestamp())
        frames.append(_yahoo_window(encoded_symbol, p1, p2))
        y += 4
    frames = [f for f in frames if not f.empty]
    if not frames:
        raise ValueError("Yahoo returned no data in any window")
    return pd.concat(frames, ignore_index=True)


def f_tv(spec, freq):
    """TradeGlob/TradingView with a hard timeout: the call runs in a daemon thread and is abandoned if it hangs."""
    import threading
    if not ENABLE_TRADEGLOB:
        raise RuntimeError("TradeGlob disabled")
    if _tv_fails[0] >= TV_MAX_CONSECUTIVE_FAILS:
        raise RuntimeError("TradingView skipped after repeated failures")
    symbol, exchange = spec
    box = {}

    def work():
        try:
            from tradeglob import TradeGlobFetcher
            box["data"] = TradeGlobFetcher().get_ohlcv(symbol, exchange, "Daily" if freq == "D" else "Monthly", n_bars=10000)
        except Exception as exc:
            box["err"] = exc

    t = threading.Thread(target=work, daemon=True)
    t.start()
    t.join(TV_TIMEOUT)
    if t.is_alive():
        _tv_fails[0] += 1
        raise RuntimeError(f"TradeGlob timeout after {TV_TIMEOUT}s")
    if "err" in box or box.get("data") is None or box["data"].empty:
        _tv_fails[0] += 1
        raise RuntimeError(f"TradeGlob failed: {str(box.get('err', 'no data'))[:100]}")
    _tv_fails[0] = 0
    data = box["data"].reset_index()
    date_col = "datetime" if "datetime" in data.columns else data.columns[0]
    return pd.DataFrame({"date": data[date_col], "value": pd.to_numeric(data["close"], errors="coerce")})


FETCH = {"wb": f_wb, "fred": f_fred, "yahoo": f_yahoo, "tv": f_tv}

# ---------------------------- transformations --------------------------------
def normalise(data, freq):
    data = data.copy()
    data["date"] = pd.to_datetime(data["date"], errors="coerce", utc=True).dt.tz_localize(None)
    data["value"] = pd.to_numeric(data["value"], errors="coerce")
    data = data.dropna(subset=["date", "value"])
    data = data[np.isfinite(data["value"])]
    data = data[(data["date"] >= START) & (data["date"] <= TODAY + pd.Timedelta(days=1))]
    data = data.sort_values("date")
    if freq == "D":
        data["date"] = data["date"].dt.normalize()
    else:
        period = {"M": "M", "Q": "Q", "A": "Y"}[freq]
        data["date"] = data["date"].dt.to_period(period).dt.to_timestamp(how="end").dt.normalize()
    return data.drop_duplicates("date", keep="last")[["date", "value"]].reset_index(drop=True)


def fill_steps(data):
    if data.empty:
        return data.assign(is_filled=0)
    end = max(data["date"].max(), TODAY.to_period("M").to_timestamp(how="end").normalize())
    try:
        full_index = pd.date_range(data["date"].min(), end, freq="ME")
    except ValueError:  # compatibility with older pandas versions
        full_index = pd.date_range(data["date"].min(), end, freq="M")
    out = data.set_index("date").reindex(full_index)
    out["is_filled"] = out["value"].isna().astype(int)
    out["value"] = out["value"].ffill()
    out.index.name = "date"
    return out.reset_index()

# ---------------------------- manual data ------------------------------------
def load_manual():
    folder = common.path("macro_manual")
    os.makedirs(folder, exist_ok=True)
    template = os.path.join(folder, "TEMPLATE_macro_manual.csv")
    if not os.path.exists(template):
        pd.DataFrame(columns=["indicator_code", "date", "value"]).to_csv(template, index=False, encoding="utf-8-sig")

    loaded = []
    for filename in sorted(glob.glob(os.path.join(folder, "*.csv"))):
        if os.path.basename(filename).upper().startswith("TEMPLATE"):
            continue
        try:
            manual = pd.read_csv(filename, encoding="utf-8-sig")
            missing = {"indicator_code", "date", "value"} - set(manual.columns)
            if missing:
                print(f"  Manual file {os.path.basename(filename)} skipped: missing {sorted(missing)}")
                continue
            for code, group in manual.groupby("indicator_code"):
                if code not in META:
                    print(f"  Manual series {code} skipped: code is not listed in IND")
                    continue
                freq = META[code][4]
                clean = normalise(group[["date", "value"]], freq)
                if not clean.empty:
                    loaded.append((code, freq, clean, os.path.basename(filename)))
        except Exception as exc:
            print(f"  Manual file {os.path.basename(filename)} could not be read: {str(exc)[:100]}")
    return loaded

# ---------------------------- output/checkpoints -----------------------------
def build_fact(frames, manual_rows):
    all_frames = list(frames)
    for code, freq, data, filename in manual_rows:
        all_frames.append(data.assign(
            is_filled=0, indicator_code=code, frequency=freq,
            source=f"manual:{filename}",
        ))
    if not all_frames:
        return pd.DataFrame(columns=[
            "indicator_code", "date", "value", "frequency", "source",
            "available_from", "is_filled",
        ])

    fact = pd.concat(all_frames, ignore_index=True, sort=False)
    fact["prio"] = fact["source"].astype(str).str.startswith("manual").astype(int)
    fact = fact.sort_values(["indicator_code", "date", "prio"])
    fact = fact.drop_duplicates(["indicator_code", "date"], keep="last").drop(columns="prio")

    step_codes = {row[0] for row in IND if row[8]}
    pieces = []
    for code, group in fact.groupby("indicator_code", sort=False):
        if code in step_codes:
            # Fill monthly policy-rate values forward. Keep the originating source label.
            source_label = group["source"].iloc[-1]
            filled = fill_steps(group[["date", "value"]])
            filled = filled.assign(
                indicator_code=code, frequency="M", source=source_label
            )
            pieces.append(filled)
        else:
            pieces.append(group)
    fact = pd.concat(pieces, ignore_index=True, sort=False)

    lag_days = fact["frequency"].map(LAG).fillna(0)
    lag_days = lag_days.where(~fact["indicator_code"].isin(step_codes), 0)   # policy rates are public the day they take effect
    fact["available_from"] = fact["date"] + pd.to_timedelta(lag_days, unit="D")
    fact = fact[[
        "indicator_code", "date", "value", "frequency", "source",
        "available_from", "is_filled",
    ]].sort_values(["indicator_code", "date"])
    for column in ("date", "available_from"):
        fact[column] = pd.to_datetime(fact[column]).dt.strftime("%Y-%m-%d")
    return fact.reset_index(drop=True)


def make_report(report_rows, fact):
    if not report_rows:
        return pd.DataFrame(columns=["indicator_code", "status", "rows", "first", "last", "auto_source", "tried"])
    report_lookup = {row["indicator_code"]: row for row in report_rows}
    try:
        raw_indices = common.read("EGX_Indices_Raw.csv")
        market_last = pd.to_datetime(raw_indices["datetime"]).max().normalize() if raw_indices is not None and len(raw_indices) else None
    except Exception:
        market_last = None

    rows = []
    for code, row in report_lookup.items():
        data = fact[(fact["indicator_code"] == code) & (fact["is_filled"] == 0)] if not fact.empty else pd.DataFrame()
        if data.empty:
            rows.append({
                "indicator_code": code, "status": "MISSING", "rows": 0,
                "first": None, "last": None, "days_stale": None,
                "out_of_range": None, "auto_source": row.get("auto_source"),
                "tried": row.get("tried", ""),
            })
            continue
        meta = META[code]
        freq, low, high = meta[4], meta[6], meta[7]
        dates = pd.to_datetime(data["date"])
        last_date = dates.max()
        out_of_range = int(((data["value"] < low) | (data["value"] > high)).sum())
        stale_days = int((TODAY - last_date).days)
        warnings = []
        if stale_days > MAXAGE[freq]:
            warnings.append("STALE")
        if out_of_range:
            warnings.append(f"{out_of_range} VALUES OUT OF SANE RANGE")
        if freq == "D" and market_last is not None and (market_last - last_date).days > 7:
            warnings.append("ENDS BEFORE EGX DATA")
        rows.append({
            "indicator_code": code,
            "status": "WARN: " + ", ".join(warnings) if warnings else "OK",
            "rows": len(data), "first": dates.min().strftime("%Y-%m-%d"),
            "last": last_date.strftime("%Y-%m-%d"), "days_stale": stale_days,
            "out_of_range": out_of_range, "auto_source": row.get("auto_source"),
            "tried": row.get("tried", ""),
        })
    return pd.DataFrame(rows)


def save_outputs(frames, dim_rows, report_rows, manual_rows, checkpoint=False):
    fact = build_fact(frames, manual_rows)
    report = make_report(report_rows, fact)
    if not fact.empty:
        common.save(fact, "Fact_Macro.csv")
    common.save(pd.DataFrame(dim_rows), "Dim_Macro_Indicator.csv")
    report.to_csv(common.path("Macro_Collection_Report.csv"), index=False, encoding="utf-8-sig")
    if checkpoint:
        print("  [checkpoint saved]", flush=True)
    return fact, report

# ---------------------------- main collection -------------------------------
def main():
    frames, report_rows, dim_rows = [], [], []
    interrupted = False
    print("\nSafe macro collection started.")
    print(f"HTTP timeout: {HTTP_TIMEOUT}s | TradeGlob enabled: {ENABLE_TRADEGLOB}")
    print("A checkpoint is saved after each indicator. Press Ctrl+C ONCE to stop safely.\n")

    order = {"A": 0, "M": 1, "Q": 1, "D": 2}
    for code, name, category, unit, freq, sources, low, high, step in sorted(IND, key=lambda row: order[row[4]]):
        tried = []
        best = None
        usable_sources = []
        for kind, spec in sources:
            if kind == "tv" and not ENABLE_TRADEGLOB:
                tried.append(f"tv:{spec}=SKIPPED(TradeGlob disabled in safe mode)")
            else:
                usable_sources.append((kind, spec))

        for kind, spec in usable_sources:
            print(f"{code}: trying {kind} {spec} ...", flush=True)
            try:
                data = normalise(FETCH[kind](spec, freq), freq)
                if len(data) < MINROWS[freq]:
                    raise ValueError(f"only {len(data)} usable rows; minimum is {MINROWS[freq]}")
                tried.append(f"{kind}:{spec}=OK({len(data)} rows)")
                if best is None or data["date"].max() > best[2]["date"].max():
                    best = (kind, spec, data)
                age = (TODAY - data["date"].max()).days
                if age <= MAXAGE[freq]:
                    break
            except KeyboardInterrupt:
                interrupted = True
                print("\nCtrl+C received. Saving all completed indicators now...", flush=True)
                break
            except Exception as exc:
                tried.append(f"{kind}:{spec}=ERR({str(exc)[:100]})")
                print(f"  -> unavailable: {str(exc)[:120]}", flush=True)

        if best is not None:
            source, spec, data = best
            frames.append(data.assign(
                is_filled=0, indicator_code=code, frequency=freq,
                source=f"{source}:{spec}",
            ))
            selected_source = f"{source}:{spec}"
            print(f"{code}: {len(data):,} rows via {source}", flush=True)
        else:
            selected_source = None
            if not usable_sources:
                tried.append("no automatic source enabled/defined")
            print(f"{code}: NO AUTOMATIC DATA", flush=True)

        dim_rows.append({
            "indicator_code": code, "name": name, "category": category,
            "unit": unit, "frequency": freq,
            "assumed_release_lag_days": 0 if step else LAG[freq],
            "series_used": selected_source,
        })
        report_rows.append({
            "indicator_code": code, "auto_source": selected_source,
            "tried": " | ".join(tried),
        })

        # Save after every indicator, so a later connection failure cannot erase prior results.
        save_outputs(frames, dim_rows, report_rows, [], checkpoint=True)
        if interrupted:
            break

    manual_rows = load_manual()
    for code, freq, data, filename in manual_rows:
        print(f"{code}: {len(data)} manual rows from {filename}", flush=True)
        matching = [row for row in dim_rows if row["indicator_code"] == code]
        if matching and not matching[0].get("series_used"):
            matching[0]["series_used"] = "manual"

    fact, final_report = save_outputs(frames, dim_rows, report_rows, manual_rows, checkpoint=False)
    if interrupted:
        print("\nStopped safely. All completed indicators were saved. The interrupted indicator may be missing or partial.")
    else:
        print("\nCollection finished.")

    if not final_report.empty:
        print(final_report[["indicator_code", "status", "rows", "first", "last"]].to_string(index=False))
        missing_count = int((final_report["status"] == "MISSING").sum())
        warning_count = int(final_report["status"].astype(str).str.startswith("WARN").sum())
        print(f"\nReport: {common.path('Macro_Collection_Report.csv')}")
        print(f"Fact rows: {len(fact):,} | Missing indicators: {missing_count} | Warnings: {warning_count}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted during finalization. The last per-indicator checkpoint should still be available.")