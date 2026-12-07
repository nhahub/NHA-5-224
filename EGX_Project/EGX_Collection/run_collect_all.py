"""Runs the collection steps in order, then the consistency check.
python run_collect_all.py              -> everything
python run_collect_all.py 03 04        -> only these steps (01 tickers, 02 master, 03 prices, 04 indices, 05 dividends, 06 financials, 07 check)"""
import subprocess, sys, glob
steps = sorted(glob.glob("0[1-7]_*.py"))
want = sys.argv[1:]
for s in steps:
    if want and s[:2] not in want: continue
    print(f"\n===== {s} =====", flush=True)
    rc = subprocess.run([sys.executable, s]).returncode
    if rc: print(f"!! {s} failed (exit {rc}) - continuing with the next step")
