#!/usr/bin/env python3
"""
screener_pull.py — pull a company snapshot from screener.in into a long-format
metrics CSV (`metric,value,unit,period,source`).

Usage:
    python3 screener_pull.py <SLUG> [--consolidated] [--out FILE] [--date YYYY-MM-DD]
    python3 screener_pull.py --search "northern arc"      # resolve name -> slug
    python3 screener_pull.py <SLUG> --file page.html      # parse a saved page (offline/testing)

It extracts:
  * the header "top ratios" block (market cap, CMP, P/E, book value, ROCE, ROE, ...)
  * the latest column of the Quarterly Results table (revenue, net profit, OPM/financing
    margin, gross/net NPA, EPS) — works for both bank and non-bank layouts
  * compounded sales / profit growth and the latest annual ROE from the "ranges" tables

Output is long format so heterogeneous per-sector metrics share one schema:
    metric,value,unit,period,source

Operational metrics screener does NOT carry (CASA, AUM, order book, EV mix, ...) are not
emitted here — fill those in by hand from the concall / investor PPT (see research/UPDATE.md).
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import ssl
import subprocess
import sys
import urllib.parse
import urllib.request

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120 Safari/537.36"
)
BASE = "https://www.screener.in"


def fetch(url: str) -> str:
    """Fetch a URL. Prefer curl (handles CA roots cleanly on macOS where the
    python.org build often can't); fall back to urllib, then to an unverified
    context as a last resort."""
    if shutil.which("curl"):
        out = subprocess.run(
            ["curl", "-sSL", "-A", UA, url],
            capture_output=True, text=True, timeout=40,
        )
        if out.returncode == 0 and out.stdout:
            return out.stdout
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read().decode("utf-8", "ignore")
    except urllib.error.URLError:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:
            return resp.read().decode("utf-8", "ignore")


def strip_tags(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def clean_number(s: str) -> str | None:
    """Pull the first numeric token (handles ₹, %, commas, Cr.) -> plain string or None."""
    s = s.replace(",", "")
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    return m.group(0) if m else None


# --------------------------------------------------------------------------- search
def search(query: str) -> list[dict]:
    url = f"{BASE}/api/company/search/?q={urllib.parse.quote(query)}"
    return json.loads(fetch(url))


# --------------------------------------------------------------------------- top ratios
def parse_top_ratios(doc: str) -> dict[str, str]:
    block = re.search(r'<ul[^>]*id="top-ratios"[^>]*>(.*?)</ul>', doc, re.S)
    out: dict[str, str] = {}
    if not block:
        return out
    for li in re.findall(r"<li[^>]*>(.*?)</li>", block.group(1), re.S):
        nm = re.search(r'class="name">(.*?)</span>', li, re.S)
        if not nm:
            continue
        name = strip_tags(nm.group(1))
        value = strip_tags(re.sub(r'<span class="name">.*?</span>', "", li, flags=re.S))
        out[name] = re.sub(r"\s+", " ", value).strip()
    return out


# --------------------------------------------------------------------------- data tables
def parse_section_table(doc: str, section_id: str) -> tuple[list[str], dict[str, list[str]]]:
    """Return (period headers, {row_label: [cell values...]}) for a #section's data-table."""
    sec = re.search(
        rf'<section[^>]*id="{section_id}"[^>]*>(.*?)</section>', doc, re.S
    )
    if not sec:
        return [], {}
    tbl = re.search(r"<table[^>]*data-table[^>]*>(.*?)</table>", sec.group(1), re.S)
    if not tbl:
        return [], {}
    table = tbl.group(1)

    thead = re.search(r"<thead>(.*?)</thead>", table, re.S)
    periods: list[str] = []
    if thead:
        periods = [strip_tags(th) for th in re.findall(r"<th[^>]*>(.*?)</th>", thead.group(1), re.S)]
        periods = [p for p in periods if p]  # drop the empty leading cell

    rows: dict[str, list[str]] = {}
    tbody = re.search(r"<tbody>(.*?)</tbody>", table, re.S)
    body = tbody.group(1) if tbody else table
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", body, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        if not cells:
            continue
        label = strip_tags(cells[0]).rstrip("+").strip()
        if not label:
            continue
        rows[label] = [strip_tags(c) for c in cells[1:]]
    return periods, rows


def latest(periods: list[str], values: list[str]) -> tuple[str | None, str | None]:
    """Return (value, period) of the rightmost non-empty cell."""
    for i in range(len(values) - 1, -1, -1):
        v = clean_number(values[i])
        if v is not None:
            period = periods[i] if i < len(periods) else None
            return v, period
    return None, None


def parse_ranges(doc: str) -> dict[str, str]:
    """Compounded Sales/Profit growth + Stock price CAGR + ROE ranges tables."""
    out: dict[str, str] = {}
    for tbl in re.findall(r'<table class="ranges-table">(.*?)</table>', doc, re.S):
        title_m = re.search(r"<th[^>]*>(.*?)</th>", tbl, re.S)
        if not title_m:
            continue
        title = strip_tags(title_m.group(1)).lower()
        key = None
        if "sales growth" in title:
            key = "sales_growth"
        elif "profit growth" in title:
            key = "profit_growth"
        elif "return on equity" in title:
            key = "roe_hist"
        if not key:
            continue
        for tr in re.findall(r"<tr>(.*?)</tr>", tbl, re.S):
            cells = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
            if len(cells) == 2:
                span = strip_tags(cells[0]).rstrip(":").lower().replace(" ", "")
                val = clean_number(strip_tags(cells[1]))
                if val is not None:
                    out[f"{key}_{span}"] = val
    return out


# --------------------------------------------------------------------------- mapping
# top-ratio label -> (metric key, unit)
TOP_MAP = {
    "Market Cap": ("market_cap", "INR_Cr"),
    "Current Price": ("cmp", "INR"),
    "Stock P/E": ("pe", "x"),
    "Book Value": ("book_value", "INR"),
    "Dividend Yield": ("dividend_yield", "pct"),
    "ROCE": ("roce", "pct"),
    "ROE": ("roe", "pct"),
    "Face Value": ("face_value", "INR"),
}
# quarterly row label -> (metric key, unit). Both bank & non-bank layouts covered.
QUARTER_MAP = {
    "Sales": ("revenue", "INR_Cr"),
    "Revenue": ("revenue", "INR_Cr"),
    "Operating Profit": ("operating_profit", "INR_Cr"),
    "OPM %": ("opm", "pct"),
    "Financing Profit": ("financing_profit", "INR_Cr"),
    "Financing Margin %": ("financing_margin", "pct"),
    "Net Profit": ("net_profit", "INR_Cr"),
    "EPS in Rs": ("eps", "INR"),
    "Gross NPA %": ("gnpa", "pct"),
    "Net NPA %": ("nnpa", "pct"),
}


def collect(doc: str) -> list[tuple[str, str, str, str]]:
    """Return list of (metric, value, unit, period)."""
    rows: list[tuple[str, str, str, str]] = []

    top = parse_top_ratios(doc)
    for label, (key, unit) in TOP_MAP.items():
        if label in top:
            v = clean_number(top[label])
            if v is not None:
                rows.append((key, v, unit, "current"))
    # 52-week high / low comes as "₹ 76.9 / 50.0"
    if "High / Low" in top:
        nums = re.findall(r"-?\d+(?:\.\d+)?", top["High / Low"].replace(",", ""))
        if len(nums) >= 2:
            rows.append(("high_52w", nums[0], "INR", "52w"))
            rows.append(("low_52w", nums[1], "INR", "52w"))

    periods, qrows = parse_section_table(doc, "quarters")
    seen: set[str] = set()
    for label, (key, unit) in QUARTER_MAP.items():
        if label in qrows and key not in seen:
            v, period = latest(periods, qrows[label])
            if v is not None:
                rows.append((key, v, unit, period or "latest_q"))
                seen.add(key)

    for key, val in parse_ranges(doc).items():
        rows.append((key, val, "pct", "hist"))

    return rows


def to_csv(rows: list[tuple[str, str, str, str]], date: str) -> str:
    out = ["metric,value,unit,period,source"]
    for metric, value, unit, period in rows:
        out.append(f"{metric},{value},{unit},{period},screener")
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("slug", nargs="?", help="screener slug, e.g. EQUITASBNK")
    ap.add_argument("--search", metavar="QUERY", help="resolve a name to a slug and exit")
    ap.add_argument("--consolidated", action="store_true", help="use the /consolidated/ page")
    ap.add_argument("--file", help="parse a saved HTML file instead of fetching")
    ap.add_argument("--out", help="write CSV to this path instead of stdout")
    ap.add_argument("--date", default="", help="snapshot date (informational)")
    args = ap.parse_args()

    if args.search:
        for hit in search(args.search):
            print(f"{hit['url']:40s} {hit['name']}")
        return 0

    if not args.slug and not args.file:
        ap.error("provide a SLUG, --file, or --search")

    if args.file:
        doc = open(args.file, encoding="utf-8", errors="ignore").read()
    else:
        path = f"/company/{args.slug}/consolidated/" if args.consolidated else f"/company/{args.slug}/"
        doc = fetch(BASE + path)

    rows = collect(doc)
    if not rows:
        print("no metrics parsed — page layout may have changed", file=sys.stderr)
        return 1
    csv = to_csv(rows, args.date)
    if args.out:
        with open(args.out, "w") as f:
            f.write(csv)
        print(f"wrote {len(rows)} metrics -> {args.out}", file=sys.stderr)
    else:
        sys.stdout.write(csv)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
