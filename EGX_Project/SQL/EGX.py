

import csv
import math
import queue
import re
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

try:
    import pyodbc
except ImportError: 
    pyodbc = None
from PIL import Image, ImageDraw, ImageTk

IMAGE_PATH = r"C:/Users/janae/Music/EGX_Project/SQL/WhatsApp Image 2026-12-02 at 10.26.35 AM.jpeg"
SERVER = r"localhost"
DATABASE = "EGX_DB"
USE_WINDOWS_AUTH = True
USER, PASSWORD = "sa", ""
DRIVER = "ODBC Driver 17 for SQL Server"
MAX_ROWS = 5000
QUERY_FILE = "QUERIES.sql"  # Current SQL query file name

# ---------- Theme ----------
SIDE_BG = "#060C18"
MAIN_BG = "#08101F"
CARD = "#0C1729"
RAISED = "#13213A"
HOVER = "#1B2D4F"
BORDER = "#1C2C4A"
GOLD = "#D9A441"
GOLD2 = "#F0C96B"
GOLD_DIM = "#8F6B22"
GREEN = "#22C58B"
RED = "#F0566A"
BLUE = "#5BB8F0"
TEXT = "#E9E4D6"
MUTED = "#8A94AB"
WHITE = "#FFFFFF"
ROW_A = "#0B1526"
ROW_B = "#0F1B31"
SEL_BG = "#243A63"
PALETTE = ["#F0C96B", "#5BB8F0", "#22C58B", "#F0566A", "#B58CFF", "#FF9F5A", "#5EE6D0", "#E58AC6"]

FONT_SERIF = "Georgia"
FONT_SANS = "Segoe UI"
FONT_MONO = "Consolas"
SC = 1.0  # DPI scale, set at start-up

NAV = {
    "Overview": ("⌂", "Market Overview"),
    "Prices": ("↗", "Stock Analysis"),
    "Financials": ("▥", "Financials"),
    "Dividends": ("◔", "Dividends"),
    "Indices": ("▲", "Indices"),
    "Macro": ("◍", "Macro Economy"),
    "Quality": ("✓", "Data Quality"),
}

YEARISH = re.compile(r"^(year|yr|month|quarter|weeknumber)$", re.I)
SIGNED_NAME = re.compile(r"change|return|_pct|margin|roe|growth", re.I)
DANGER = re.compile(r"\b(DROP|TRUNCATE|DELETE|UPDATE|INSERT|ALTER|CREATE|MERGE|EXEC|EXECUTE)\b", re.I)

SQL_INDICES = (
    "SELECT index_code, datetime, [close] FROM (SELECT index_code, datetime, [close], "
    "ROW_NUMBER() OVER (PARTITION BY index_code ORDER BY datetime DESC) rn FROM Fact_Indices) x "
    "WHERE rn <= 40 ORDER BY index_code, datetime"
)
SQL_VOL = "SELECT TOP 14 datetime, SUM(volume) FROM Fact_Prices GROUP BY datetime ORDER BY datetime DESC"
SQL_COUNTS = (
    "SELECT (SELECT COUNT(*) FROM Dim_Company), (SELECT COUNT(DISTINCT sector) FROM Dim_Company), "
    "(SELECT MAX(datetime) FROM Fact_Prices)"
)
SQL_SECT = "SELECT TOP 8 COUNT(*) FROM Dim_Company GROUP BY sector ORDER BY COUNT(*) DESC"

SQL_HL = [
    (
        "kw",
        re.compile(
            r"\b(SELECT|FROM|WHERE|GROUP BY|ORDER BY|JOIN|LEFT|RIGHT|INNER|CROSS|ON|AS|AND|OR|NOT|IN|IS|NULL|WITH|"
            r"TOP|DISTINCT|COUNT|SUM|AVG|MIN|MAX|ROUND|CASE|WHEN|THEN|ELSE|END|OVER|PARTITION|BY|ASC|DESC|"
            r"HAVING|UNION|ALL|EXISTS|BETWEEN|LIKE|ISNULL|NULLIF|COALESCE|DATEADD|DATEDIFF|YEAR|MONTH|LAG|"
            r"ROW_NUMBER|CAST|GETDATE|ABS)\b",
            re.I,
        ),
    ),
    ("num", re.compile(r"\b\d+(\.\d+)?\b")),
    ("str", re.compile(r"'[^']*'")),
    ("cm", re.compile(r"--[^\n]*")),
]


# ==============================================================================
# Helpers
# ==============================================================================
def S(n):
    """Scale a pixel value by the screen DPI factor."""
    return int(round(n * SC))


def connect():
    if pyodbc is None:
        raise RuntimeError("pyodbc is not installed (pip install pyodbc)")
    cs = f"DRIVER={{{DRIVER}}};SERVER={SERVER};DATABASE={DATABASE};TrustServerCertificate=yes;"
    cs += "Trusted_Connection=yes;" if USE_WINDOWS_AUTH else f"UID={USER};PWD={PASSWORD};"
    return pyodbc.connect(cs, autocommit=True, timeout=10)


def find_query_file():
    """Find QUERIES.sql even if the app is launched from a different folder."""
    script_dir = Path(__file__).resolve().parent
    image_dir = Path(IMAGE_PATH).expanduser().parent
    candidates = [
        script_dir / QUERY_FILE,
        script_dir / "SQL" / QUERY_FILE,
        Path.cwd() / QUERY_FILE,
        Path.cwd() / "SQL" / QUERY_FILE,
        image_dir / QUERY_FILE,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate

    search_dirs = []
    for folder in [script_dir, script_dir / "SQL", Path.cwd(), Path.cwd() / "SQL", image_dir]:
        if folder.is_dir() and folder not in search_dirs:
            search_dirs.append(folder)

    for folder in search_dirs:
        for candidate in folder.glob("*.sql"):
            if candidate.name.lower() == QUERY_FILE.lower():
                return candidate
        for candidate in folder.glob("QUERIES*.sql"):
            if candidate.is_file():
                return candidate
    return None


def load_queries(path):
    out, name, grp, buf = [], None, None, []
    file_p = Path(path)
    if not file_p.is_file():
        return []
    for line in file_p.read_text(encoding="utf-8-sig").splitlines():
        m = re.match(r"\s*--\s*\[(.+?)\]\s*(.+)", line)
        if m:
            if name:
                out.append((grp, name, "\n".join(buf).strip()))
            grp, name, buf = m.group(1), m.group(2).strip(), []
        elif name:
            buf.append(line)
    if name:
        out.append((grp, name, "\n".join(buf).strip()))
    return out


def find_background():
    here = Path(__file__).parent
    cands = [Path(IMAGE_PATH), here / IMAGE_PATH]
    for c in cands:
        if c.is_file():
            return c
    for pat in ("*.jpg", "*.jpeg", "*.png"):
        for f in sorted(here.glob(pat)):
            if re.search(r"egx|background|bg|whatsapp", f.name, re.I):
                return f
    return None


def is_num(v):
    return isinstance(v, (int, float, Decimal)) and not isinstance(v, bool)


def compact(v):
    a = abs(v)
    for lim, s in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if a >= lim:
            return f"{v / lim:,.2f}{s}"
    return f"{v:,.2f}"


def short(v):
    """Short axis label (1.5M, 250K, 0.25)."""
    a = abs(v)
    for lim, s in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if a >= lim:
            return f"{v / lim:.4g}{s}"
    return f"{v:.4g}"


def fmt_cell(v, col=""):
    if v is None:
        return ""
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, (float, Decimal)):
        f = float(v)
        try:
            return f"{f:,.0f}" if f == int(f) and abs(f) >= 1000 else f"{f:,.2f}"
        except (ValueError, OverflowError):
            return str(v)
    if isinstance(v, int):
        return str(v) if YEARISH.match(col) else f"{v:,}"
    if isinstance(v, (date, datetime)):
        return v.strftime("%Y-%m-%d")
    return str(v)


def mix(c1, c2, t):
    """Blend two #rrggbb colours (t=0 -> c1, t=1 -> c2)."""
    a = [int(c1[i : i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i : i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def nice_ticks(lo, hi, n=5):
    if hi == lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = mag
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag:
            step = m * mag
            break
    start = math.floor(lo / step) * step
    ticks, v = [], start
    while v < hi + step * 0.999:
        ticks.append(round(v, 10))
        v += step
        if len(ticks) > 12:
            break
    return ticks


def col_kind(rows, j):
    vals = [r[j] for r in rows if r[j] is not None]
    if not vals:
        return "empty"
    if all(isinstance(v, (date, datetime)) for v in vals):
        return "date"
    if all(is_num(v) for v in vals):
        return "num"
    return "text"


def build_chart_spec(cols, rows):
    """Decide how to chart a result set. Returns a dict or None."""
    n = len(rows)
    if n < 2 or len(cols) < 2:
        return None
    kinds = [col_kind(rows, j) for j in range(len(cols))]

    m = None  # measure = last numeric column that is not a year/month
    for j in range(len(cols) - 1, -1, -1):
        if kinds[j] == "num" and not YEARISH.match(cols[j]):
            m = j
            break
    if m is None:
        return None
    measure = cols[m]
    signed_name = bool(SIGNED_NAME.search(measure))
    others = [j for j in range(len(cols)) if j != m]
    low = {cols[j].lower(): j for j in others}
    tcols = [j for j in others if kinds[j] == "text"]
    yj = [j for j in others if kinds[j] == "num" and YEARISH.match(cols[j])]
    dj = [j for j in others if kinds[j] == "date"]

    xmode, xcol = None, None
    if "year" in low and "month" in low and kinds[low["year"]] == "num" and kinds[low["month"]] == "num":
        xmode = "ym"
    elif dj:
        xmode, xcol = "date", dj[0]
    elif yj:
        xmode, xcol = "year", yj[0]

    # ---- time series (line chart) -------------------------------------------
    if xmode:
        g = tcols[0] if tcols else None

        def key_label(r):
            if xmode == "ym":
                y, mo = r[low["year"]], r[low["month"]]
                if y is None or mo is None:
                    return None
                return int(y) * 100 + int(mo), f"{int(y)}-{int(mo):02d}"
            v = r[xcol]
            if v is None:
                return None
            if xmode == "date":
                return v.toordinal(), fmt_cell(v)
            return v, str(v)

        groups, labmap = {}, {}
        for r in rows:
            kl = key_label(r)
            if kl is None or r[m] is None:
                continue
            gname = fmt_cell(r[g], cols[g]) if g is not None else measure
            groups.setdefault(gname, {})[kl[0]] = float(r[m])
            labmap[kl[0]] = kl[1]
        keys = sorted(labmap)
        ng = len(groups)
        if ng:
            npts = sum(len(d) for d in groups.values()) / ng
            if len(keys) >= 3 and npts >= 3 and (ng > 1 or len(keys) >= 12):
                items = list(groups.items())
                if len(items) > 8:
                    items.sort(key=lambda kv: -sum(abs(x) for x in kv[1].values()))
                    items = items[:8]
                series = [dict(name=nm, values=[d.get(k) for k in keys]) for nm, d in items]
                allv = [v for s in series for v in s["values"] if v is not None]
                return dict(
                    kind="line",
                    measure=measure,
                    xs=[labmap[k] for k in keys],
                    series=series,
                    signed=min(allv) < 0,
                    note=f"{ng} series" if ng > 1 else "",
                )

    # ---- ranking (bar chart) --------------------------------------------------
    def bar_label(r):
        try:
            if xmode == "ym":
                return f"{int(r[low['year']])}-{int(r[low['month']]):02d}"
            parts = []
            if tcols:
                parts.append(fmt_cell(r[tcols[0]], cols[tcols[0]]))
            if yj:
                parts.append(fmt_cell(r[yj[0]], cols[yj[0]]))
            if not parts:
                parts.append(fmt_cell(r[others[0]], cols[others[0]]))
            return " · ".join(parts)
        except (TypeError, ValueError):
            return "—"

    labels, values = [], []
    for r in rows:
        if r[m] is None:
            continue
        labels.append(bar_label(r))
        values.append(float(r[m]))
    if len(values) < 2:
        return None
    total = len(values)
    labels, values = labels[:15], values[:15]
    return dict(
        kind="bar",
        measure=measure,
        labels=labels,
        values=values,
        signed=min(values) < 0 or signed_name,
        note=f"first 15 of {total}" if total > 15 else "",
    )


def compose_bg(raw, W, H, footer_h):
    """Scale the image 'cover' style (no distortion), then darken the bottom strip for the status text."""
    resample = getattr(Image, "Resampling", Image).LANCZOS
    s = max(W / raw.width, H / raw.height)
    bw, bh = W / s, H / s
    left = (raw.width - bw) * 0.78  # keep the building (top-right) in view
    top = (raw.height - bh) * 0.5
    img = raw.resize((W, H), resample, box=(left, top, left + bw, top + bh)).convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    band = footer_h + 26
    for y in range(band):
        a = int(215 * (y / band) ** 1.3)
        d.line([(0, H - band + y), (W, H - band + y)], fill=(2, 6, 14, a))
    return Image.alpha_composite(img, ov).convert("RGB")


def make_gradient_bg():
    """Fallback if no image is found."""
    w, h = 1600, 900
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        d.line([(0, y), (w, y)], fill=mix("#050B18", "#0B1A33", y / h))
    return im


def init_fonts(root):
    global FONT_SANS, FONT_SERIF, FONT_MONO
    fams = {f.lower(): f for f in tkfont.families(root)}

    def pick(prefs, default):
        for p in prefs:
            if p.lower() in fams:
                return fams[p.lower()]
        return default

    FONT_SANS = pick(["Segoe UI", "SF Pro Text", "Helvetica Neue", "Inter", "Arial"], "TkDefaultFont")
    FONT_SERIF = pick(["Georgia", "Cambria", "Palatino Linotype", "Times New Roman"], FONT_SANS)
    FONT_MONO = pick(["Cascadia Mono", "Consolas", "Menlo", "Courier New"], "TkFixedFont")


def make_btn(parent, text, cmd, kind="ghost", parent_bg=CARD):
    bg, fg, hov = {
        "primary": (GOLD, "#1A1305", GOLD2),
        "ghost": (RAISED, TEXT, HOVER),
        "quiet": (parent_bg, MUTED, RAISED),
    }[kind]
    b = tk.Label(parent, text=text, bg=bg, fg=fg, font=(FONT_SANS, 9, "bold"), padx=S(14), pady=S(5), cursor="hand2")
    b.bind("<Button-1>", lambda e: cmd())
    b.bind("<Enter>", lambda e: b.config(bg=hov))
    b.bind("<Leave>", lambda e: b.config(bg=bg))
    return b


# ==============================================================================
# Custom widgets
# ==============================================================================
class FlowFrame(tk.Frame):
    """Wraps its children onto new lines when the window gets narrow (used for the query chips)."""

    def __init__(self, parent, bg, gap=8):
        super().__init__(parent, bg=bg, height=S(34))
        self.items, self.gap = [], gap
        self.bind("<Configure>", lambda e: self.reflow())

    def clear(self):
        for b in self.items:
            b.destroy()
        self.items = []

    def add(self, w):
        self.items.append(w)

    def reflow(self):
        w = self.winfo_width()
        if w < 20:
            return
        x = y = rowh = 0
        for b in self.items:
            bw, bh = b.winfo_reqwidth(), b.winfo_reqheight()
            if x + bw > w and x > 0:
                x, y, rowh = 0, y + rowh + self.gap, 0
            b.place(x=x, y=y)
            x += bw + self.gap
            rowh = max(rowh, bh)
        self.configure(height=max(S(34), y + rowh))


class KpiCard(tk.Canvas):
    def __init__(self, parent, title):
        super().__init__(parent, bg=CARD, highlightthickness=1, highlightbackground=BORDER, height=S(96))
        self.title, self.value, self.sub, self.sub_color = title, "—", "", MUTED
        self.spark, self.kind = None, "line"
        self.f_t = tkfont.Font(family=FONT_SANS, size=8, weight="bold")
        self.f_v = tkfont.Font(family=FONT_SANS, size=18, weight="bold")
        self.f_s = tkfont.Font(family=FONT_SANS, size=9)
        self.bind("<Configure>", lambda e: self.draw())

    def set(self, value, sub="", sub_color=MUTED, spark=None, kind="line", title=None):
        if title:
            self.title = title
        self.value, self.sub, self.sub_color, self.spark, self.kind = value, sub, sub_color, spark, kind
        self.draw()

    def draw(self):
        self.delete("all")
        W, H = self.winfo_width(), self.winfo_height()
        if W < 40:
            return
        self.create_rectangle(0, 0, S(3), H, fill=GOLD_DIM, outline="")
        self.create_text(S(18), S(20), text=self.title.upper(), anchor="w", fill=MUTED, font=self.f_t)
        self.create_text(S(18), S(50), text=self.value, anchor="w", fill=WHITE, font=self.f_v)
        self.create_text(S(18), S(78), text=self.sub, anchor="w", fill=self.sub_color, font=self.f_s)
        sp = [float(v) for v in (self.spark or []) if v is not None]
        if len(sp) < 2:
            return
        sw = min(S(96), int(W * 0.33))
        x0, x1, y0, y1 = W - S(14) - sw, W - S(14), S(26), H - S(20)
        lo, hi = min(sp), max(sp)
        span = (hi - lo) or 1
        col = GOLD2
        if self.kind == "line":
            col = GREEN if sp[-1] >= sp[0] else RED
            pts = []
            for i, v in enumerate(sp):
                pts += [x0 + i * (x1 - x0) / (len(sp) - 1), y1 - (v - lo) / span * (y1 - y0)]
            self.create_line(*pts, fill=col, width=2, smooth=True)
            self.create_oval(pts[-2] - 3, pts[-1] - 3, pts[-2] + 3, pts[-1] + 3, fill=col, outline="")
        else:
            bw = (x1 - x0) / len(sp)
            for i, v in enumerate(sp):
                h = max(2, (v - min(0, lo)) / (hi - min(0, lo) or 1) * (y1 - y0))
                c = GOLD2 if i == len(sp) - 1 else GOLD_DIM
                self.create_rectangle(x0 + i * bw + 1, y1 - h, x0 + (i + 1) * bw - 2, y1, fill=c, outline="")


class Tile(tk.Frame):
    """Small stat tile for the insights card."""

    def __init__(self, parent, caption, accent):
        super().__init__(parent, bg=RAISED, highlightthickness=1, highlightbackground=BORDER)
        tk.Label(self, text=caption, bg=RAISED, fg=accent, font=(FONT_SANS, 7, "bold")).pack(anchor="w", padx=10, pady=(8, 0))
        self.v = tk.Label(self, text="—", bg=RAISED, fg=WHITE, font=(FONT_SANS, 13, "bold"))
        self.v.pack(anchor="w", padx=10)
        self.s = tk.Label(self, text="", bg=RAISED, fg=MUTED, font=(FONT_SANS, 8))
        self.s.pack(anchor="w", padx=10, pady=(0, 8))

    def set(self, v, s=""):
        self.v.config(text=v)
        self.s.config(text=s if len(s) <= 24 else s[:23] + "…")


class ChartView(tk.Canvas):
    """Bar chart for rankings, line chart (multi-series) for time series, both with hover tooltips."""

    def __init__(self, parent):
        super().__init__(parent, bg=CARD, highlightthickness=0)
        self.spec, self.geo = None, None
        self.f8 = tkfont.Font(family=FONT_SANS, size=8)
        self.f8b = tkfont.Font(family=FONT_SANS, size=8, weight="bold")
        self.f9 = tkfont.Font(family=FONT_SANS, size=9)
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Motion>", self._motion)
        self.bind("<Leave>", lambda e: self.delete("hover"))

    def set_spec(self, spec):
        self.spec = spec
        self.draw()

    # ---- helpers ----------------------------------------------------------
    def _fit(self, text, px, font):
        if font.measure(text) <= px:
            return text
        while text and font.measure(text + "…") > px:
            text = text[:-1]
        return text + "…"

    def _tip(self, x, y, lines):
        W, H = self.winfo_width(), self.winfo_height()
        pad = 8
        w = max(self.f8b.measure(t) for t, _ in lines) + pad * 2
        h = len(lines) * 16 + pad * 2 - 4
        x0 = x + 14 if x + 14 + w < W - 4 else x - 14 - w
        y0 = min(max(4, y - h / 2), H - h - 4)
        self.create_rectangle(x0, y0, x0 + w, y0 + h, fill="#16264A", outline=GOLD_DIM, tags="hover")
        for i, (t, c) in enumerate(lines):
            self.create_text(x0 + pad, y0 + pad + 6 + i * 16, text=t, anchor="w", fill=c, font=self.f8b, tags="hover")

    # ---- drawing ----------------------------------------------------------
    def draw(self):
        self.delete("all")
        self.geo = None
        W, H = self.winfo_width(), self.winfo_height()
        if W < 80 or H < 60:
            return
        sp = self.spec
        if not sp:
            self.create_text(W / 2, H / 2 - 12, text="◔", fill=GOLD_DIM, font=(FONT_SANS, 30))
            self.create_text(W / 2, H / 2 + 22, text="No chart for this result", fill=MUTED, font=self.f9)
            self.create_text(W / 2, H / 2 + 42, text="Pick a ranking or a time-series query", fill=GOLD_DIM, font=self.f8)
            return
        self.create_text(16, 16, text=sp["measure"].replace("_", " ").upper(), anchor="w", fill=GOLD2, font=self.f8b)
        if sp.get("note"):
            self.create_text(W - 14, 16, text=sp["note"], anchor="e", fill=MUTED, font=self.f8)
        if sp["kind"] == "bar":
            self._draw_bar(W, H)
        else:
            self._draw_line(W, H)

    def _draw_bar(self, W, H):
        sp = self.spec
        labels, values = sp["labels"], sp["values"]
        n = len(values)
        top, bot, pad = 38, H - 14, 16
        lw = min(max(self.f9.measure(l) for l in labels) + 8, int(W * 0.36))
        x0, x1 = pad + lw + 10, W - 74
        vmin, vmax = min(0, min(values)), max(0, max(values))
        span = (vmax - vmin) or 1
        zero = x0 + (0 - vmin) / span * (x1 - x0)
        rh = min(34, (bot - top) / n)
        bh = max(8, rh * 0.56)
        rows = []
        for k, v in enumerate(values):
            cy = top + rh * (k + 0.5)
            rows.append((cy - rh / 2, cy + rh / 2))
            self.create_rectangle(x0, cy - bh / 2, x1, cy + bh / 2, fill=ROW_B, outline="")
            xv = x0 + (v - vmin) / span * (x1 - x0)
            xa, xb = sorted((zero, xv))
            xb = max(xb, xa + 2)
            if sp["signed"]:
                col = GREEN if v >= 0 else RED
            else:
                col = mix(GOLD2, GOLD_DIM, (k / max(1, n - 1)) * 0.55)
            self.create_rectangle(xa, cy - bh / 2, xb, cy + bh / 2, fill=col, outline="")
            self.create_rectangle(xa, cy - bh / 2, xb, cy - bh / 2 + bh * 0.32, fill=mix(col, WHITE, 0.22), outline="")
            self.create_text(pad, cy, text=self._fit(labels[k], lw, self.f9), anchor="w", fill=TEXT, font=self.f9)
            if v >= 0:
                self.create_text(xb + 8, cy, text=compact(v), anchor="w", fill=MUTED, font=self.f8)
            else:
                self.create_text(xa - 8, cy, text=compact(v), anchor="e", fill=MUTED, font=self.f8)
        if vmin < 0:
            self.create_line(zero, top - 4, zero, bot, fill=MUTED)
        self.geo = dict(kind="bar", rows=rows, W=W, pad=pad - 6)

    def _draw_line(self, W, H):
        sp = self.spec
        xs, series = sp["xs"], sp["series"]
        n = len(xs)
        multi = len(series) > 1
        left, right = 58, 18
        top = 56 if multi else 38
        bot = H - 32
        allv = [v for s in series for v in s["values"] if v is not None]
        lo, hi = min(allv), max(allv)
        if sp["signed"]:
            lo, hi = min(lo, 0), max(hi, 0)
        ticks = nice_ticks(lo, hi, 5)
        ylo, yhi = ticks[0], ticks[-1]
        pw, ph = W - left - right, bot - top

        def fx(i):
            return left + (i / (n - 1) if n > 1 else 0.5) * pw

        def fy(v):
            return bot - (v - ylo) / ((yhi - ylo) or 1) * ph

        stride = max(1, n // 700)
        idxs = list(range(0, n, stride))
        if idxs[-1] != n - 1:
            idxs.append(n - 1)

        # area under a single series
        if not multi:
            pts = [(fx(i), fy(series[0]["values"][i])) for i in idxs if series[0]["values"][i] is not None]
            if len(pts) > 1:
                poly = [c for p in pts for c in p] + [pts[-1][0], bot, pts[0][0], bot]
                self.create_polygon(*poly, fill=mix(CARD, PALETTE[0], 0.13), outline="")
        # grid + y labels
        for t in ticks:
            y = fy(t)
            self.create_line(left, y, W - right, y, fill="#17264A" if t != 0 else MUTED)
            self.create_text(left - 8, y, text=short(t), anchor="e", fill=MUTED, font=self.f8)
        # x labels
        k = max(2, min(6, int(pw / 110)))
        if n > 1:
            for q in range(k):
                i = round(q * (n - 1) / (k - 1))
                anc = "w" if q == 0 else ("e" if q == k - 1 else "center")
                self.create_text(fx(i), bot + 16, text=xs[i], anchor=anc, fill=MUTED, font=self.f8)
        # lines
        for si, s in enumerate(series):
            col = PALETTE[si % len(PALETTE)]
            seg = []
            for i in idxs:
                v = s["values"][i]
                if v is None:
                    if len(seg) >= 4:
                        self.create_line(*seg, fill=col, width=2, smooth=False)
                    seg = []
                    continue
                seg += [fx(i), fy(v)]
            if len(seg) >= 4:
                self.create_line(*seg, fill=col, width=2)
            if n <= 24:
                for i in idxs:
                    v = s["values"][i]
                    if v is not None:
                        self.create_oval(fx(i) - 3, fy(v) - 3, fx(i) + 3, fy(v) + 3, fill=col, outline=CARD)
        # legend
        if multi:
            lx, ly = 16, 36
            for si, s in enumerate(series):
                nm = self._fit(s["name"], 120, self.f8)
                w = self.f8.measure(nm) + 26
                if lx + w > W - 10:
                    lx, ly = 16, ly + 14
                col = PALETTE[si % len(PALETTE)]
                self.create_oval(lx, ly - 4, lx + 8, ly + 4, fill=col, outline="")
                self.create_text(lx + 14, ly, text=nm, anchor="w", fill=TEXT, font=self.f8)
                lx += w
        self.geo = dict(kind="line", n=n, left=left, pw=pw, top=top, bot=bot, fx=fx, fy=fy)

    # ---- hover --------------------------------------------------------------
    def _motion(self, e):
        g = self.geo
        if not g:
            return
        self.delete("hover")
        sp = self.spec
        if g["kind"] == "bar":
            for k, (y0, y1) in enumerate(g["rows"]):
                if y0 <= e.y < y1:
                    self.create_rectangle(g["pad"], y0 + 1, g["W"] - 6, y1 - 1, outline=GOLD_DIM, tags="hover")
                    self._tip(e.x, e.y, [(sp["labels"][k], TEXT), (f"{sp['values'][k]:,.2f}", GOLD2)])
                    return
        else:
            n = g["n"]
            if n < 1 or not (g["left"] - 6 <= e.x <= g["left"] + g["pw"] + 6):
                return
            i = round((e.x - g["left"]) / (g["pw"] or 1) * (n - 1)) if n > 1 else 0
            i = max(0, min(n - 1, i))
            x = g["fx"](i)
            self.create_line(x, g["top"], x, g["bot"], fill=GOLD_DIM, dash=(3, 3), tags="hover")
            lines = [(sp["xs"][i], MUTED)]
            for si, s in enumerate(sp["series"]):
                v = s["values"][i]
                if v is None:
                    continue
                col = PALETTE[si % len(PALETTE)]
                y = g["fy"](v)
                self.create_oval(x - 4, y - 4, x + 4, y + 4, fill=col, outline=WHITE, tags="hover")
                lines.append((f"{s['name']}: {compact(v)}", col))
            self._tip(x, e.y, lines)


# ==============================================================================
# Main application
# ==============================================================================
class App(tk.Tk):
    HEADER, FOOTER, SIDE_W, MARGIN = 160, 52, 214, 16

    def __init__(self):
        super().__init__()
        global SC
        init_fonts(self)
        try:
            SC = max(1.0, self.winfo_fpixels("1i") / 96)
        except Exception:
            SC = 1.0
        self.title("EGX INSIGHTS | SQL Explorer")
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(S(1500), sw - 60), min(S(930), sh - 90)
        self.geometry(f"{w}x{h}+{max(0, (sw - w) // 2)}+{max(0, (sh - h) // 2 - 20)}")
        self.minsize(min(S(1180), sw - 40), min(S(720), sh - 80))
        self.configure(bg=SIDE_BG)

        self.cv = tk.Canvas(self, highlightthickness=0, bg=SIDE_BG)
        self.cv.pack(fill="both", expand=True)

        # background image
        self.bg_raw, self.bg_tk, self.bg_job = None, None, None
        f = find_background()
        try:
            self.bg_raw = Image.open(f).convert("RGB") if f else make_gradient_bg()
        except Exception as e:  # noqa: BLE001
            print("Background image error:", e)
            self.bg_raw = make_gradient_bg()

        self.query_path = find_query_file()
        self.queries = load_queries(self.query_path) if self.query_path else []
        self.groups = {}
        for g, n, q in self.queries:
            self.groups.setdefault(g, []).append((n, q))

        self.msgs = queue.Queue()
        self.token = 0
        self.cur_group, self.cur_name = None, ""
        self.result = None
        self.sort_state = (None, False)
        self.hl_job = self.filter_job = None
        self.sql_open = True
        self.nav, self.chips = {}, []
        self.pw_ready = False
        self.filter_var = tk.StringVar()
        self.filter_var.trace_add("write", lambda *_: self._filter_later())

        self._style()
        self._build_ui()
        self.bind("<F5>", lambda e: self.run())
        self.after(80, self._poll)
        self.after(250, self.refresh_dashboard)
        if self.groups:
            self.select_group(next(iter(self.groups)))
        else:
            if self.query_path:
                self.set_status(
                    f"{self.query_path.name} found, but no query sections were recognized. "
                    "Use headers like: -- [Group] Query name",
                    RED,
                )
            else:
                self.set_status(
                    f"{QUERY_FILE} not found. Put it beside EGX.py or inside an SQL subfolder.",
                    RED,
                )

    # ------------------------------------------------------------------ style
    def _style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(
            "Treeview",
            background=ROW_A,
            fieldbackground=ROW_A,
            foreground=TEXT,
            rowheight=S(30),
            borderwidth=0,
            font=(FONT_SANS, 10),
        )
        s.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        s.configure(
            "Treeview.Heading",
            background="#15233F",
            foreground=GOLD2,
            font=(FONT_SANS, 9, "bold"),
            relief="flat",
            borderwidth=0,
            padding=(S(10), S(8)),
        )
        s.map("Treeview.Heading", background=[("active", "#1F3258")])
        s.map("Treeview", background=[("selected", SEL_BG)], foreground=[("selected", GOLD2)])
        for orient in ("Vertical", "Horizontal"):
            s.configure(
                f"Dark.{orient}.TScrollbar",
                background="#25375E",
                troughcolor=CARD,
                bordercolor=CARD,
                lightcolor="#25375E",
                darkcolor="#25375E",
                arrowcolor=MUTED,
                gripcount=0,
                arrowsize=S(12),
            )
            s.map(f"Dark.{orient}.TScrollbar", background=[("active", "#3A5288")])

    # --------------------------------------------------------------- building
    def card(self, parent, title):
        outer = tk.Frame(parent, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        head = tk.Frame(outer, bg=CARD)
        head.pack(fill="x", padx=S(14), pady=(S(10), S(8)))
        tk.Frame(head, bg=GOLD, width=3, height=S(14)).pack(side="left", padx=(0, S(8)))
        tk.Label(head, text=title, bg=CARD, fg=GOLD2, font=(FONT_SANS, 9, "bold")).pack(side="left")
        return outer, head

    def _build_ui(self):
        cv = self.cv
        M, HEADER = S(self.MARGIN), S(self.HEADER)
        self.bg_item = cv.create_image(0, 0, anchor="nw")

        # header (drawn over the picture)
        cv.create_text(S(40) + 2, S(38) + 2, text="EGX INSIGHTS", anchor="w", fill="#000000", font=(FONT_SERIF, 27, "bold"))
        cv.create_text(S(40), S(38), text="EGX INSIGHTS", anchor="w", fill=GOLD2, font=(FONT_SERIF, 27, "bold"))
        cv.create_text(
            S(42), S(70), text="SQL EXPLORER   ·   EGYPTIAN EXCHANGE ANALYTICS", anchor="w", fill="#B9C2D6", font=(FONT_SANS, 9, "bold")
        )

        pill = tk.Frame(cv, bg="#07101D", highlightthickness=1, highlightbackground=GOLD_DIM)
        self.conn_lbl = tk.Label(pill, text="●  Connecting…", bg="#07101D", fg=GOLD2, font=(FONT_SANS, 9, "bold"), padx=S(12), pady=S(5))
        self.conn_lbl.pack(side="left")
        rf = tk.Label(pill, text="⟳  Refresh", bg=RAISED, fg=TEXT, font=(FONT_SANS, 9, "bold"), padx=S(12), pady=S(5), cursor="hand2")
        rf.pack(side="left")
        rf.bind("<Button-1>", lambda e: self.refresh_dashboard())
        rf.bind("<Enter>", lambda e: rf.config(bg=HOVER))
        rf.bind("<Leave>", lambda e: rf.config(bg=RAISED))
        cv.create_window(S(42), S(92), anchor="nw", window=pill)

        # footer status (over the darkened strip)
        self.status_id = cv.create_text(S(30), 0, text="Ready", anchor="w", fill=MUTED, font=(FONT_SANS, 9))
        self.srv_id = cv.create_text(0, 0, text=f"{SERVER}   ›   {DATABASE}", anchor="e", fill=GOLD2, font=(FONT_SANS, 9, "bold"))

        # sidebar
        side = tk.Frame(cv, bg=SIDE_BG, highlightthickness=1, highlightbackground=BORDER)
        self.side_win = cv.create_window(M, HEADER, anchor="nw", window=side)
        tk.Label(side, text="ANALYSIS", bg=SIDE_BG, fg=GOLD_DIM, font=(FONT_SANS, 8, "bold")).pack(anchor="w", padx=S(18), pady=(S(20), S(8)))
        navbox = tk.Frame(side, bg=SIDE_BG)
        navbox.pack(fill="x", padx=S(8))
        for g in self.groups:
            self._nav(navbox, g)
        tk.Label(side, text="Ctrl+Enter  ·  run query\nF5  ·  re-run", justify="left", bg=SIDE_BG, fg=MUTED, font=(FONT_SANS, 8)).pack(
            side="bottom", anchor="w", padx=S(18), pady=S(16)
        )

        # main area
        main = tk.Frame(cv, bg=MAIN_BG, highlightthickness=1, highlightbackground=BORDER)
        self.main_win = cv.create_window(M * 2 + S(self.SIDE_W), HEADER, anchor="nw", window=main)
        body = tk.Frame(main, bg=MAIN_BG)
        body.pack(fill="both", expand=True, padx=S(14), pady=S(14))

        # KPI row
        kf = tk.Frame(body, bg=MAIN_BG)
        kf.pack(fill="x", pady=(0, S(12)))
        self.kcards = []
        for i, t in enumerate(("EGX 30", "EGX 70", "EGX 100", "Listed Companies", "Trading Volume")):
            kf.columnconfigure(i, weight=1, uniform="k")
            k = KpiCard(kf, t)
            k.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else S(5), 0 if i == 4 else S(5)))
            k.set("—", "waiting for data…")
            self.kcards.append(k)

        # chips
        self.chipbar = FlowFrame(body, MAIN_BG)
        self.chipbar.pack(fill="x", pady=(0, S(12)))

        # work area (resizable split)
        self.pw = tk.PanedWindow(body, orient="horizontal", sashwidth=S(10), bg=MAIN_BG, bd=0, sashrelief="flat", opaqueresize=True)
        self.pw.pack(fill="both", expand=True)
        left = tk.Frame(self.pw, bg=MAIN_BG)
        right = tk.Frame(self.pw, bg=MAIN_BG)
        self.pw.add(left, minsize=S(520), stretch="always")
        self.pw.add(right, minsize=S(360), stretch="never")
        self.pw.bind("<Configure>", self._pw_init)

        # --- editor
        sc, sh = self.card(left, "SQL EDITOR")
        sc.pack(fill="x", pady=(0, S(10)))
        self.qname = tk.Label(sh, text="", bg=CARD, fg=MUTED, font=(FONT_SANS, 9))
        self.qname.pack(side="left", padx=S(10))
        self.btn_toggle = make_btn(sh, "Hide", self.toggle_sql, "quiet")
        self.btn_toggle.pack(side="right")
        make_btn(sh, "Copy", self.copy_sql, "ghost").pack(side="right", padx=S(6))
        make_btn(sh, "▶  Run", lambda: self.run(), "primary").pack(side="right")

        self.sql_body = tk.Frame(sc, bg=CARD)
        self.sql_body.pack(fill="x", padx=S(12), pady=(0, S(12)))
        wrap = tk.Frame(self.sql_body, bg="#050A14", highlightthickness=1, highlightbackground=BORDER)
        wrap.pack(fill="x")
        self.sql = tk.Text(
            wrap,
            height=6,
            bg="#050A14",
            fg=TEXT,
            insertbackground=GOLD,
            selectbackground=SEL_BG,
            relief="flat",
            font=(FONT_MONO, 10),
            padx=S(12),
            pady=S(8),
            wrap="none",
            undo=True,
        )
        ev = ttk.Scrollbar(wrap, orient="vertical", command=self.sql.yview, style="Dark.Vertical.TScrollbar")
        self.sql.configure(yscrollcommand=ev.set)
        ev.pack(side="right", fill="y")
        self.sql.pack(side="left", fill="x", expand=True)
        for tag, col in (("kw", GOLD2), ("num", BLUE), ("str", GREEN), ("cm", MUTED)):
            self.sql.tag_configure(tag, foreground=col)
        self.sql.bind("<KeyRelease>", self._hl_later)
        self.sql.bind("<Control-Return>", lambda e: (self.run(), "break")[1])

        # --- results
        rc, rh = self.card(left, "RESULTS")
        rc.pack(fill="both", expand=True)
        make_btn(rh, "⇩  Export CSV", self.export_csv, "ghost").pack(side="right")
        fwrap = tk.Frame(rh, bg="#050A14", highlightthickness=1, highlightbackground=BORDER)
        fwrap.pack(side="right", padx=S(8))
        tk.Label(fwrap, text="⌕", bg="#050A14", fg=GOLD_DIM, font=(FONT_SANS, 11)).pack(side="left", padx=(S(8), 0))
        tk.Entry(
            fwrap, textvariable=self.filter_var, width=18, bg="#050A14", fg=TEXT, insertbackground=GOLD, relief="flat", font=(FONT_SANS, 9)
        ).pack(side="left", padx=S(6), pady=S(5))
        self.info = tk.Label(rh, text="", bg=CARD, fg=MUTED, font=(FONT_SANS, 9))
        self.info.pack(side="left", padx=S(10))

        tb = tk.Frame(rc, bg=CARD)
        tb.pack(fill="both", expand=True, padx=S(12), pady=(0, S(12)))
        tb.rowconfigure(0, weight=1)
        tb.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(tb, show="headings", selectmode="browse")
        vs = ttk.Scrollbar(tb, orient="vertical", command=self.tree.yview, style="Dark.Vertical.TScrollbar")
        hs = ttk.Scrollbar(tb, orient="horizontal", command=self.tree.xview, style="Dark.Horizontal.TScrollbar")
        self.tree.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vs.grid(row=0, column=1, sticky="ns")
        hs.grid(row=1, column=0, sticky="ew")
        self.tree.tag_configure("odd", background=ROW_A)
        self.tree.tag_configure("even", background=ROW_B)
        self.tree.tag_configure("pos", foreground=GREEN)
        self.tree.tag_configure("neg", foreground=RED)

        # --- chart + insights
        cc, _ = self.card(right, "DATA VISUALIZATION")
        cc.pack(fill="both", expand=True, pady=(0, S(10)))
        self.chart = ChartView(cc)
        self.chart.pack(fill="both", expand=True, padx=S(6), pady=(0, S(8)))

        ic, _ = self.card(right, "KEY INSIGHTS")
        ic.pack(fill="x")
        grid = tk.Frame(ic, bg=CARD)
        grid.pack(fill="x", padx=S(12), pady=(0, S(12)))
        specs = [("ROWS", GOLD2), ("HIGHEST", GREEN), ("LOWEST", RED), ("AVERAGE", BLUE), ("TOTAL", GOLD2), ("MEDIAN", BLUE)]
        self.tiles = []
        for i, (cap, acc) in enumerate(specs):
            grid.columnconfigure(i % 3, weight=1, uniform="t")
            t = Tile(grid, cap, acc)
            t.grid(row=i // 3, column=i % 3, sticky="ew", padx=S(3), pady=S(3))
            self.tiles.append(t)

        cv.bind("<Configure>", self._on_canvas)

    def _pw_init(self, e):
        if self.pw_ready or e.width < 500:
            return
        self.pw_ready = True
        self.pw.after(30, lambda: self.pw.sash_place(0, int(self.pw.winfo_width() * 0.6), 0))

    def _on_canvas(self, e):
        W, H = e.width, e.height
        M, HEADER, FOOTER = S(self.MARGIN), S(self.HEADER), S(self.FOOTER)
        body_h = max(S(300), H - HEADER - FOOTER)
        side_w = S(self.SIDE_W)
        self.cv.itemconfigure(self.side_win, width=side_w, height=body_h)
        self.cv.coords(self.main_win, M * 2 + side_w, HEADER)
        self.cv.itemconfigure(self.main_win, width=max(S(600), W - M * 3 - side_w), height=body_h)
        self.cv.coords(self.status_id, S(30), H - FOOTER // 2 + S(4))
        self.cv.coords(self.srv_id, W - S(30), H - FOOTER // 2 + S(4))
        if self.bg_job:
            self.after_cancel(self.bg_job)
        self.bg_job = self.after(60, self._render_bg)

    def _render_bg(self):
        W, H = self.cv.winfo_width(), self.cv.winfo_height()
        if W < 50 or H < 50 or self.bg_raw is None:
            return
        img = compose_bg(self.bg_raw, W, H, S(self.FOOTER))
        self.bg_tk = ImageTk.PhotoImage(img)
        self.cv.itemconfigure(self.bg_item, image=self.bg_tk)
        self.cv.tag_lower(self.bg_item)

    # ------------------------------------------------------------- navigation
    def _nav(self, parent, g):
        icon, label = NAV.get(g, ("•", g))
        row = tk.Frame(parent, bg=SIDE_BG, cursor="hand2")
        row.pack(fill="x", pady=2)
        bar = tk.Frame(row, bg=SIDE_BG, width=3)
        bar.pack(side="left", fill="y")
        ic = tk.Label(row, text=icon, bg=SIDE_BG, fg=MUTED, font=(FONT_SANS, 12), width=2, cursor="hand2")
        ic.pack(side="left", padx=(S(10), 0), pady=S(9))
        lb = tk.Label(row, text=label, anchor="w", bg=SIDE_BG, fg=MUTED, font=(FONT_SANS, 10), cursor="hand2")
        lb.pack(side="left", fill="x", expand=True, padx=(S(4), 0))
        cnt = tk.Label(row, text=str(len(self.groups[g])), bg=SIDE_BG, fg=GOLD_DIM, font=(FONT_SANS, 8, "bold"), cursor="hand2")
        cnt.pack(side="right", padx=S(12))
        self.nav[g] = dict(row=row, bar=bar, ic=ic, lb=lb, cnt=cnt)
        for w in (row, ic, lb, cnt):
            w.bind("<Button-1>", lambda e, g=g: self.select_group(g))
            w.bind("<Enter>", lambda e, g=g: self._nav_paint(g, "hover"))
            w.bind("<Leave>", lambda e, g=g: self._nav_paint(g, "sel" if g == self.cur_group else "idle"))

    def _nav_paint(self, g, state):
        if state == "hover" and g == self.cur_group:
            return
        w = self.nav[g]
        bg = {"sel": RAISED, "hover": "#0E1A30", "idle": SIDE_BG}[state]
        fg = {"sel": GOLD2, "hover": TEXT, "idle": MUTED}[state]
        for k in ("row", "ic", "lb", "cnt"):
            w[k].config(bg=bg)
        w["ic"].config(fg=fg)
        w["lb"].config(fg=fg)
        w["bar"].config(bg=GOLD if state == "sel" else bg)

    def select_group(self, g, auto=True):
        self.cur_group = g
        for k in self.nav:
            self._nav_paint(k, "sel" if k == g else "idle")
        self.chipbar.clear()
        self.chips = []
        for name, q in self.groups.get(g, []):
            b = tk.Label(self.chipbar, text=name, bg=RAISED, fg=MUTED, font=(FONT_SANS, 9, "bold"), padx=S(14), pady=S(6), cursor="hand2")
            b._qname, b._sel = name, False
            b.bind("<Button-1>", lambda e, n=name, q=q: self.pick(n, q))
            b.bind("<Enter>", lambda e, b=b: b.config(bg=GOLD2 if b._sel else HOVER, fg="#1A1305" if b._sel else TEXT))
            b.bind("<Leave>", lambda e, b=b: b.config(bg=GOLD if b._sel else RAISED, fg="#1A1305" if b._sel else MUTED))
            self.chipbar.add(b)
            self.chips.append(b)
        self.chipbar.reflow()
        if self.groups.get(g):
            self.pick(*self.groups[g][0], auto=auto)

    def pick(self, name, q, auto=False):
        for b in self.chips:
            b._sel = b._qname == name
            b.config(bg=GOLD if b._sel else RAISED, fg="#1A1305" if b._sel else MUTED)
        self.run(q, name, auto=auto)

    # -------------------------------------------------------------- dashboard
    def refresh_dashboard(self):
        self.conn_lbl.config(text="●  Connecting…", fg=GOLD2)
        threading.Thread(target=self._kpi_worker, daemon=True).start()

    def _kpi_worker(self):
        try:
            conn = connect()
        except Exception as e:  # noqa: BLE001
            self.msgs.put(("conn_error", str(e)))
            return
        out = {}
        try:
            cur = conn.cursor()
            for key, sql in (("idx", SQL_INDICES), ("vol", SQL_VOL), ("cnt", SQL_COUNTS), ("sec", SQL_SECT)):
                try:
                    cur.execute(sql)
                    out[key] = [tuple(r) for r in cur.fetchall()]
                except Exception:  # noqa: BLE001
                    out[key] = []
            self.msgs.put(("kpi", out))
        finally:
            conn.close()

    @staticmethod
    def _delta(last, prev, extra=""):
        if prev in (None, 0):
            return extra, MUTED
        ch = (last - prev) / abs(prev) * 100
        arrow = "▲" if ch >= 0 else "▼"
        txt = f"{arrow} {abs(ch):.2f}%"
        return (txt + ("   ·   " + extra if extra else "")), (GREEN if ch >= 0 else RED)

    @staticmethod
    def _dfmt(d):
        return d.strftime("%d %b %Y") if isinstance(d, (date, datetime)) else str(d)

    def _apply_kpi(self, d):
        series, orig = {}, {}
        for code, dt, cl in d["idx"]:
            if cl is not None:
                k = re.sub(r"[^A-Z0-9]", "", str(code).upper())
                series.setdefault(k, []).append((dt, float(cl)))
                orig[k] = str(code)
        chosen = [k for k in ("EGX30", "EGX70", "EGX100") if k in series]
        chosen += [k for k in series if k not in chosen][: 3 - len(chosen)]
        for i, k in enumerate(chosen[:3]):
            pts = series[k]
            vals = [v for _, v in pts]
            sub, col = self._delta(vals[-1], vals[-2] if len(vals) > 1 else None, self._dfmt(pts[-1][0]))
            self.kcards[i].set(f"{vals[-1]:,.2f}", sub, col, vals, "line", title=orig[k] if k not in ("EGX30", "EGX70", "EGX100") else None)
        for i in range(len(chosen), 3):
            self.kcards[i].set("—", "no index data", MUTED)

        vol = [(dt, float(v)) for dt, v in d["vol"] if v is not None][::-1]
        if vol:
            vals = [v for _, v in vol]
            sub, col = self._delta(vals[-1], vals[-2] if len(vals) > 1 else None, self._dfmt(vol[-1][0]))
            self.kcards[4].set(compact(vals[-1]), sub, col, vals, "bars")
        last = None
        if d["cnt"]:
            n, ns, last = d["cnt"][0]
            self.kcards[3].set(f"{n:,}", f"{ns} sectors", MUTED, [r[0] for r in d["sec"]][::-1], "bars")
        tail = f"  ·  last data {self._dfmt(last)}" if last else ""
        self.conn_lbl.config(text="●  Connected" + tail, fg=GREEN)

    # ------------------------------------------------------------------ query
    def run(self, q=None, name=None, auto=False):
        if q is None:
            q = self.sql.get("1.0", "end").strip()
        if not q.strip():
            return
        name = name or "Custom query"
        if not auto and DANGER.search(re.sub(r"--[^\n]*", "", q)):
            if not messagebox.askyesno("Warning", "This query modifies data. Execute anyway?"):
                return
        if q != self.sql.get("1.0", "end").strip():
            self.set_sql(q)
        self.qname.config(text=f"›  {name}")
        self.token += 1
        threading.Thread(target=self._worker, args=(self.token, q, name, auto), daemon=True).start()
        self.set_status(f"Running {name}…", GOLD2)

    def _worker(self, tok, q, name, auto):
        t0 = time.time()
        try:
            conn = connect()
            try:
                cur = conn.cursor()
                cur.execute(q)
                while cur.description is None and cur.nextset():
                    pass
                if cur.description is None:
                    self.msgs.put(("done", tok, name, cur.rowcount, time.time() - t0))
                    return
                cols = [c[0] for c in cur.description]
                rows = cur.fetchmany(MAX_ROWS + 1)
            finally:
                conn.close()
            trunc = len(rows) > MAX_ROWS
            self.msgs.put(("rows", tok, name, cols, [tuple(r) for r in rows[:MAX_ROWS]], trunc, time.time() - t0))
        except Exception as e:  # noqa: BLE001
            self.msgs.put(("error", tok, name, str(e), auto))

    def _poll(self):
        try:
            while True:
                self._handle(self.msgs.get_nowait())
        except queue.Empty:
            pass
        self.after(80, self._poll)

    def _handle(self, m):
        k = m[0]
        if k == "kpi":
            self._apply_kpi(m[1])
        elif k == "conn_error":
            self.conn_lbl.config(text="●  Offline  (click Refresh)", fg=RED)
            self.set_status("Cannot connect: " + m[1].replace("\n", " ")[:140], RED)
        elif k == "rows":
            if m[1] != self.token:
                return
            _, _, name, cols, rows, trunc, secs = m
            self.cur_name = name
            self.result = (cols, rows)
            self.sort_state = (None, False)
            self.filter_var.set("")
            self.set_status(
                f"{name}  ·  {len(rows):,} rows{' (truncated)' if trunc else ''}  ·  {secs * 1000:,.0f} ms", GREEN
            )
            self.render()
        elif k == "done":
            if m[1] == self.token:
                self.set_status(f"Done ({m[3]} rows affected)", GREEN)
        elif k == "error":
            if m[1] != self.token:
                return
            self.set_status("Error: " + m[3].replace("\n", " ")[:140], RED)
            if not m[4]:
                messagebox.showerror("Query error", m[3])

    def set_status(self, text, color=MUTED):
        self.cv.itemconfigure(self.status_id, text=text, fill=color)

    # ---------------------------------------------------------------- results
    def render(self):
        cols, rows = self.result
        self.fill_table()
        spec = build_chart_spec(cols, rows)
        self.chart.set_spec(spec)
        self.build_insights(cols, rows, spec)

    def _filter_later(self):
        if self.filter_job:
            self.after_cancel(self.filter_job)
        self.filter_job = self.after(200, self.fill_table)

    def fill_table(self):
        if not self.result:
            return
        cols, all_rows = self.result
        rows = all_rows
        q = self.filter_var.get().strip().lower()
        if q:
            rows = [r for r in all_rows if any(q in fmt_cell(v, cols[j]).lower() for j, v in enumerate(r))]
        self.info.config(text=f"{len(rows):,} of {len(all_rows):,} rows" if q else f"{len(rows):,} rows")

        tr = self.tree
        tr.delete(*tr.get_children())
        ids = [f"c{j}" for j in range(len(cols))]
        tr["columns"] = ids
        fnt = tkfont.Font(family=FONT_SANS, size=10)

        # columns that are coloured / get arrows
        sj = next(
            (
                j
                for j, c in enumerate(cols)
                if re.search(r"change|return", c, re.I) and any(is_num(r[j]) for r in all_rows[:50])
            ),
            None,
        )
        neg_cols = [
            j
            for j, c in enumerate(cols)
            if j != sj and re.search(r"pct|margin|roe|free_cash|net_income|growth", c, re.I) and any(is_num(r[j]) for r in all_rows[:50])
        ]
        sidx, sdesc = self.sort_state
        for j, c in enumerate(cols):
            sample = [fmt_cell(r[j], c) for r in all_rows[:150]]
            numeric = any(is_num(r[j]) for r in all_rows[:50] if r[j] is not None)
            head = c.replace("_", " ").upper() + ("  ▼" if sidx == j and sdesc else "  ▲" if sidx == j else "")
            w = max([fnt.measure(head)] + [fnt.measure(s) for s in sample]) + S(34)
            tr.heading(ids[j], text=head, anchor="e" if numeric else "w", command=lambda j=j: self.sort_by(j))
            tr.column(ids[j], width=max(S(90), min(S(320), w)), anchor="e" if numeric else "w", stretch=False)

        for n, r in enumerate(rows):
            tags = ["odd" if n % 2 == 0 else "even"]
            vals = [fmt_cell(v, cols[j]) for j, v in enumerate(r)]
            if sj is not None and is_num(r[sj]):
                tags.append("pos" if r[sj] >= 0 else "neg")
                vals[sj] = ("▲ " if r[sj] >= 0 else "▼ ") + vals[sj]
            elif any(is_num(r[j]) and r[j] < 0 for j in neg_cols):
                tags.append("neg")
            tr.insert("", "end", values=vals, tags=tags)

    def sort_by(self, j):
        if not self.result:
            return
        cols, rows = self.result
        rev = self.sort_state == (j, False)
        nn = [r for r in rows if r[j] is not None]
        nul = [r for r in rows if r[j] is None]
        try:
            nn.sort(key=lambda r: r[j], reverse=rev)
        except TypeError:
            nn.sort(key=lambda r: str(r[j]), reverse=rev)
        self.sort_state = (j, rev)
        self.result = (cols, nn + nul)
        self.fill_table()

    def build_insights(self, cols, rows, spec):
        t = self.tiles
        t[0].set(f"{len(rows):,}", f"{len(cols)} columns")
        pts = []  # (label, value)
        if spec and spec["kind"] == "bar":
            pts = list(zip(spec["labels"], spec["values"]))
        elif spec:
            for s in spec["series"]:
                for x, v in zip(spec["xs"], s["values"]):
                    if v is not None:
                        pts.append((f"{s['name']} · {x}" if len(spec["series"]) > 1 else x, v))
        if not pts:
            for tile in t[1:]:
                tile.set("—", "")
            return
        vals = [v for _, v in pts]
        hi = max(pts, key=lambda p: p[1])
        lo = min(pts, key=lambda p: p[1])
        sv = sorted(vals)
        mid = len(sv) // 2
        med = sv[mid] if len(sv) % 2 else (sv[mid - 1] + sv[mid]) / 2
        t[1].set(compact(hi[1]), hi[0])
        t[2].set(compact(lo[1]), lo[0])
        t[3].set(compact(sum(vals) / len(vals)), f"{len(vals):,} values")
        if spec["kind"] == "bar":
            t[4].set(compact(sum(vals)), spec["measure"].replace("_", " "))
        else:
            s0 = spec["series"][0]
            last = next((v for v in reversed(s0["values"]) if v is not None), None)
            t[4].set(compact(last) if last is not None else "—", "latest · " + spec["xs"][-1])
        t[5].set(compact(med), spec["measure"].replace("_", " "))

    # ----------------------------------------------------------------- editor
    def set_sql(self, q):
        self.sql.delete("1.0", "end")
        self.sql.insert("1.0", q)
        self.highlight()

    def _hl_later(self, _=None):
        if self.hl_job:
            self.after_cancel(self.hl_job)
        self.hl_job = self.after(150, self.highlight)

    def highlight(self):
        t = self.sql
        for tag, _ in SQL_HL:
            t.tag_remove(tag, "1.0", "end")
        txt = t.get("1.0", "end-1c")
        for tag, pat in SQL_HL:
            for m in pat.finditer(txt):
                t.tag_add(tag, f"1.0+{m.start()}c", f"1.0+{m.end()}c")

    def toggle_sql(self):
        if self.sql_open:
            self.sql_body.pack_forget()
            self.btn_toggle.config(text="Show")
        else:
            self.sql_body.pack(fill="x", padx=S(12), pady=(0, S(12)))
            self.btn_toggle.config(text="Hide")
        self.sql_open = not self.sql_open

    def copy_sql(self):
        self.clipboard_clear()
        self.clipboard_append(self.sql.get("1.0", "end").strip())
        self.set_status("SQL copied to clipboard", GREEN)

    def export_csv(self):
        if not self.result:
            return
        cols, rows = self.result
        fn = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile=re.sub(r"[^\w\-]+", "_", self.cur_name or "export") + ".csv",
        )
        if not fn:
            return
        with open(fn, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)
        self.set_status(f"Exported {len(rows):,} rows to {fn}", GREEN)


if __name__ == "__main__":
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:  # noqa: BLE001
        pass
    App().mainloop()