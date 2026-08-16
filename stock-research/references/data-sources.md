# Data sources: what to fetch, from where, and how

## Source hierarchy

Use primary sources and preserve their reporting period. In order of preference:

1. **Screener.in** (Indian stocks) — market/valuation ratios, latest-quarter financials,
   and compounded historical growth. `scripts/screener_pull.py` is the standard puller.
2. **NSE/BSE exchange filings** — operational metrics, audited balance-sheet values,
   investor presentations, earnings-call transcripts, and management projections.
3. **Company investor-relations pages** — only when the exchange archive does not expose
   the filing. Prefer the exchange-hosted copy when both exist.

For **US stocks** (not on Screener):

1. **stockanalysis.com** — price, ratios, TTM margins/FCF: `/stocks/<TICKER>/` and
   `/stocks/<TICKER>/statistics/`.
2. **SEC filings** — segment and operational figures from the Form 8-K earnings release /
   shareholder letter.

**Never** use news articles, broker estimates, or data aggregators as the source of a
reported metric or company projection. Never guess a missing value.

## 1. Screener pull (Indian stocks)

Resolve a company name to a Screener slug:

```bash
python3 scripts/screener_pull.py --search "<company name>"
```

Create the dated base CSV:

```bash
python3 scripts/screener_pull.py <SLUG> [--consolidated] \
  --date YYYY-MM-DD --out <slug>/metrics_YYYY-MM-DD.csv
```

Use `--consolidated` when the company reports consolidated statements as its primary basis
(record this once in the stock's `profile.json` so every future pull is consistent).

The script extracts:
- the header "top ratios" block: `market_cap, cmp, pe, book_value, dividend_yield, roce,
  roe, face_value, high_52w, low_52w`
- the latest Quarterly Results column: `revenue, operating_profit, opm, net_profit, eps`
  (banks/NBFCs get `financing_profit, financing_margin, gnpa, nnpa` instead of OPM)
- compounded growth ranges: `sales_growth_*`, `profit_growth_*`, `roe_hist_*`
  (TTM / 3 / 5 / 10-year variants)

Operational metrics Screener does NOT carry (CASA, AUM, order book, EV mix, NRR, …) must
be filled from company filings — see step 3 and `references/metrics.md`.

## 2. US stocks (stockanalysis.com + SEC)

- Pull price/ratio/TTM data from stockanalysis.com; segment and volume KPIs from the
  latest earnings release (8-K) or shareholder letter.
- Store prices in `USD`; store large figures in **USD billions** (`USD_Bn`). Convention:
  a value ≥ 1000 reads as trillions, so payments volume of $3.7T is stored as `3700` USD_Bn.
- `source` values are `stockanalysis` and `company`.
- Margins/FCF are typically TTM (stockanalysis); volume/segment KPIs are the latest
  quarter (company). Keep the `period` accurate for each row.
- Watch for one-offs that distort headline EPS/ROE/FCF (investment revaluation gains,
  large one-time termination fees or settlements). Note them; don't let them pollute the
  trend read.

## 3. Discover the latest exchange filings (India)

Search a date range wide enough to include the most recent results cycle.

### NSE announcements API

```bash
curl -sSL -A 'Mozilla/5.0' \
  'https://www.nseindia.com/api/corporate-announcements?index=equities&from_date=DD-MM-YYYY&to_date=DD-MM-YYYY&symbol=<NSE_SYMBOL>' \
  -o /tmp/announcements.json

jq -r '.[] | [.an_dt, .desc, .attchmntText, .attchmntFile] | @tsv' /tmp/announcements.json |
  grep -iE 'financial result|investor|presentation|transcript|earnings|analyst'
```

### BSE announcements API (dates are `YYYYMMDD`; needs Origin/Referer headers)

```bash
curl -sSL -A 'Mozilla/5.0' \
  -H 'Origin: https://www.bseindia.com' -H 'Referer: https://www.bseindia.com/' \
  'https://api.bseindia.com/BseIndiaAPI/api/AnnSubCategoryGetData/w?pageno=1&strCat=-1&strPrevDate=YYYYMMDD&strScrip=<BSE_CODE>&strSearch=P&strToDate=YYYYMMDD&strType=C&subcategory=-1' \
  -o /tmp/announcements.json

jq -r '.Table[] | [.DT_TM, .NEWSSUB, .HEADLINE, .ATTACHMENTNAME] | @tsv' /tmp/announcements.json |
  grep -iE 'financial result|investor|presentation|transcript|earnings|analyst'
```

Prefer, in order:
1. **Latest investor presentation** for operating KPIs and charts.
2. **Latest earnings-call transcript** for management guidance and definitions.
3. **Audited/unaudited results** for balance-sheet values and ratios you must calculate.

Practical gotchas learned the hard way:
- NSE archive **filenames often use a legacy prefix** different from the symbol (old
  company names, pre-demerger identities, filer IDs). Match on the announcement metadata,
  not the filename.
- Some small-caps file reliably only on **one** exchange — if NSE search comes up
  incomplete, retry on BSE with the scrip code (and vice versa).
- Some companies file **no earnings-call transcript** at all; use the media statement +
  investor presentation and AGM chairman's address for forward-looking statements.
- Some companies host the investor PPT only on their own site (which may 403 to `curl`);
  work from the press release + transcript + audited results instead.
- Verify the filing's **publication date vs covered period** — a June filing may report
  `Q4FY26`; the stored `period` must describe the data.

## 4. Download and extract a filing

NSE: `attchmntFile` is normally a directly downloadable URL. BSE: turn `ATTACHMENTNAME`
into `https://www.bseindia.com/stockinfo/AnnPdfOpen.aspx?Pname=<ATTACHMENTNAME>`.

```bash
curl -sSL -A 'Mozilla/5.0' '<url>' -o /tmp/filing.pdf
```

Extract text (any Python with `pypdf`):

```bash
python3 -c 'from pypdf import PdfReader; import sys; print("\n".join((p.extract_text() or "") for p in PdfReader(sys.argv[1]).pages))' \
  /tmp/filing.pdf > /tmp/filing.txt
```

Search with context:

```bash
grep -n -i -C 5 -E \
  'guidance|outlook|expect|target|growth|margin|order book|capex|ROA|ROE|NIM|AUM|credit cost|debt|export|R&D|working capital' \
  /tmp/filing.txt
```

If a value is only visible in a chart, render that PDF page to an image (e.g.
`pdftoppm -f <page> -l <page> -png -r 180 -singlefile /tmp/filing.pdf /tmp/page`) and read
it visually. Record a chart value **only** if it is visibly labelled and unambiguous.

## 5. Validate before finishing

```bash
# duplicate metric keys in a snapshot are a bug
awk -F, 'NR > 1 { c[$1]++ } END { for (k in c) if (c[k] > 1) print k, c[k] }' <slug>/metrics_YYYY-MM-DD.csv

# projections must be valid JSON
jq empty <slug>/projections_YYYY-MM-DD.json
```
