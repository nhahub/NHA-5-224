import subprocess, sys, glob
steps = sorted(glob.glob("0[1-7]_*.py"))
want = sys.argv[1:]
for s in steps:
    if want and s[:2] not in want: continue
    print(f"\n===== {s} =====", flush=True)
    rc = subprocess.run([sys.executable, s]).returncode
    if rc: print(f"!! {s} failed (exit {rc}) - continuing with the next step")
