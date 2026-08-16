# Metric catalog and normalization rules

## The one schema for everything

`metrics_YYYY-MM-DD.csv` — header `metric,value,unit,period,source`, one row per metric.
Long format, so heterogeneous sectors share a single schema.

- `unit` ∈ `INR | INR_Cr | USD | USD_Bn | pct | x | days | count | GW | Mn` (extend as needed,
  but stay consistent with prior snapshots of the same stock).
- `source` ∈ `screener | manual | concall` (India) or `stockanalysis | company` (US).
  Use `concall` only when the number comes from the transcript rather than a
  presentation/results table.
- `period` is the disclosed reporting period (`Q4FY26`, `FY26`, `Mar 2026`, `TTM`), never
  the download date.

## Common metrics (every stock)

| Group | Keys |
|---|---|
| Valuation | `cmp, market_cap, pe, book_value, dividend_yield, roce, roe, high_52w, low_52w, face_value` (derive `pb = cmp / book_value`) |
| Financials (latest quarter) | `revenue, operating_profit, opm, net_profit, eps` — banks/NBFCs: `financing_profit, financing_margin, gnpa, nnpa` |
| Growth/history | `sales_growth_ttm, sales_growth_3years, profit_growth_ttm, profit_growth_3years, roe_hist_lastyear` (+ 5y/10y variants) |

## Sector-specific operational metrics

These are what the aggregators do NOT carry — fill them from the investor presentation /
transcript / results filing. Per sector:

| Sector | Keys | Search terms in filings |
|---|---|---|
| bank | `nim, casa, advances_growth, deposit_growth, provision_coverage, car, roa` | NIM, CASA, advances, deposits, PCR, CRAR/CAR, annualised ROA |
| nbfc | `aum, aum_growth, gnpa, nnpa, cost_of_funds, credit_cost, car, roa` | AUM, stage 3, GNPA/NNPA, cost of funds, credit cost, CRAR |
| pharma | `export_pct, rnd_pct, de, wc_days` | export, geography, R&D, borrowings, inventory/debtor days |
| specialty-chemicals | `export_pct, de, wc_days` (+ Screener financials) | international revenue, net cash, working capital |
| auto-ancillary | `order_book, ev_mix, de, export_pct` | net order book, EV/BEV mix, powertrain, India revenue |
| apparel-exports | `ebitda_margin, capacity_pieces, offshore_revenue_pct, export_pct, net_debt, de, wc_days` | EBITDA margin (full-year headline), capacity, offshore/duty-advantaged share |
| fmcg | `cigarettes_ebit_pct` (or dominant-segment concentration), `fmcg_others_revenue, fmcg_others_growth, fmcg_others_ebitda_margin, fcf, dividend_payout, de, wc_days` | segment results table, segment EBITDA note, payout |
| adtech | `cpcu_conversions, avg_cpcu, cpcu_revenue, cpcu_revenue_pct, ebitda_margin, gross_margin, developed_markets_pct, direct_customer_revenue_pct, net_cash, patents_granted` | converted users, CPCU, developed markets |
| saas | `ebitda_margin, gross_margin, nrr, net_cash` | net revenue retention, gross margin |
| life-sciences-services | `ebitda_margin, revenue_growth_usd, top20_revenue_pct` | adjusted EBITDA, USD growth, client concentration |
| tech (US) | `revenue_ttm, revenue_growth_ttm, operating_margin, net_margin, fcf` + dominant-segment KPIs (e.g. `aws_revenue, aws_growth, aws_margin`) | segment tables in the 8-K |
| payments (US) | `net_revenue_ttm, revenue_growth_ttm, payments_volume, payments_volume_growth, cross_border_growth, transactions_growth, operating_margin, net_margin, fcf` | operational performance appendix |
| streaming (US) | `revenue_ttm, revenue_growth_ttm, operating_margin, net_margin, fcf, ad_tier_mau` | shareholder letter |
| it-services (US) | `revenue_ttm, revenue_q, revenue_growth_lc, new_bookings, bookings_growth_lc, book_to_bill, operating_margin, op_margin_q, net_margin, fcf` | growth in **local currency** (what the company guides on); mind non-calendar fiscal years |
| ai-infrastructure (US) | `revenue_ttm, revenue_growth_ttm, revenue_q, revenue_growth_q, arr, arr_growth_qoq, adj_ebitda_margin, ai_ebitda_margin, gross_margin, operating_margin, fcf, cash, contracted_power_gw` | ARR run-rate, segment adj. EBITDA, contracted power |

Adding a **new sector** = defining its metric-key set (5–10 vitals that decide the thesis)
and noting where each comes from. Keep keys `snake_case` and stable forever.

## Normalization rules

- **Preserve the disclosed period** exactly: `Q4FY26`, `FY26`, `Mar 2026`.
- **Convert rupee billions to crore** when the metric unit is `INR_Cr`
  (₹237 billion = ₹23,700 crore). Watch for results PDFs stated in **₹ lakhs**.
- **Export share**: use non-India revenue only when the geographic split is explicit
  (India revenue 51% ⇒ `export_pct = 49`).
- **Debt/equity from audited statements**: interest-bearing current + non-current
  borrowings ÷ total equity. Exclude lease liabilities unless the company defines them as
  debt. Prefer a company-disclosed D/E when available — but note whether it is **net** or
  **gross**; store the gross-basis figure for comparability and record the company's net
  figure in notes.
- **Never mix bases without labelling**: quarterly-annualised vs TTM ratios; company-
  reported full-year EBITDA margin vs an aggregator's quarterly OPM (they are different
  bases — keep both, keyed separately); standalone vs consolidated segment tables.
- **Multiple growth definitions**: use the company's headline definition and preserve the
  qualifier in notes/detail.
- **Leave a metric absent** if the filing does not support an exact value. Missing renders
  as "—"; a guessed number poisons the history.
