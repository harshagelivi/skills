---
name: stock-research
description: >-
  Given a stock — Indian or US — run end-to-end long-horizon equity research: pull
  fundamentals from primary sources only (Screener.in for Indian stocks; stockanalysis.com
  + SEC filings for US stocks; NSE/BSE exchange filings for operational metrics), apply a
  disciplined analysis layer (falsifiable hypotheses, management projections captured
  verbatim, a headline-distortion checklist), and produce a decision-oriented assessment —
  stance, conviction, action — for a 1–4 year holder. Use when the user names a stock and
  wants it researched, analysed, added to a watchlist, or re-scored with fresh data.
---

# Stock research: from a ticker to an investment bottom line

**Contract: the user passes one stock (India or US); the skill returns a research dossier
and a decisive bottom line.** The methodology was battle-tested on a real watchlist of ~26
Indian and US names across 15 sectors.

## Core principles (non-negotiable)

1. **Primary sources only.** Reported metrics come from Screener.in / stockanalysis.com,
   exchange filings (NSE/BSE/SEC), or company investor-relations documents. Never from news
   articles, broker estimates, or data aggregators. Never fill a missing value by guessing —
   a missing metric is shown as "—", not invented.
2. **Facts, forecasts, and judgment are three separate artifacts.** Reported metrics,
   management projections (what the company says will happen), and the assessment (what an
   investor should do) are kept apart. A new number or company forecast is *evidence*, not
   an automatic investment conclusion.
3. **Dated, append-only snapshots.** If the user keeps files, every output carries its date
   (`metrics_2026-08-16.csv`) and prior snapshots are never overwritten — the history *is*
   the research.
4. **Preserve the reporting period.** A filing downloaded in June may report `Q4FY26`; the
   stored `period` describes the data, not the download date.
5. **Be decisive.** The reader wants a verdict, not a list of considerations.

## The workflow (when the user passes a stock)

1. **Resolve identity + route by market.**
   - Indian name → resolve the Screener slug (`scripts/screener_pull.py --search "<name>"`),
     note NSE symbol / BSE scrip code, and whether it reports consolidated.
   - US name → ticker on stockanalysis.com + SEC filings. Not on Screener.
2. **Classify the sector** and pick its operational metric set (bank, nbfc, pharma,
   specialty-chemicals, auto-ancillary, apparel-exports, fmcg, adtech, saas,
   life-sciences-services, tech, payments, streaming, it-services, ai-infrastructure — or
   define a new set of 5–10 vitals). → `references/metrics.md`
3. **Pull market + financial fundamentals** from the primary data source
   (`scripts/screener_pull.py` for India; stockanalysis.com for US).
   → `references/data-sources.md`
4. **Fill the sector operational metrics** the aggregators don't carry, from the latest
   investor presentation / earnings-call transcript / results filing, discovered via the
   NSE/BSE announcement APIs (or the 8-K for US names). → `references/data-sources.md`
5. **Capture management projections** when disclosed — guidance / targets / outlook /
   order-book, verbatim with sources. Never convert analyst estimates into company
   projections. → `references/analysis.md`
6. **Run the distortion-trap checklist** before trusting any headline growth or valuation
   number (one-off gains, base effects, minority leakage, acquisition-aided growth, tax
   artefacts…). → `references/analysis.md`
7. **Draft or re-score hypotheses** — falsifiable theses bound to metric targets, each with
   a dated check verdict (`on-track | at-risk | broken | met | pending`).
8. **Write the assessment — the bottom line.** Four lenses (fundamentals, valuation,
   technicals, bottomLine), one stance, a conviction level, and an action. Always produced.
   → `references/analysis.md`

**First time on a stock** → steps 1–8 produce the full dossier (plus seed hypotheses the
user should edit to match their own view). **Repeat visit** → append fresh snapshots and
re-score; a **fact-only refresh** updates data and projections without touching hypotheses
or conclusions.

## Persistence model (optional but recommended)

For repeat tracking, keep one directory per stock:

```
watchlist.json                    registry: slug, name, ticker, sector type, currency
<slug>/
  profile.json                    identity + one-line thesis
  hypotheses.json                 falsifiable theses, each with a dated check history
  metrics_YYYY-MM-DD.csv          metric snapshot, long format (append-only)
  assessment_YYYY-MM-DD.json      the investment bottom line (append-only)
  projections_YYYY-MM-DD.json     management guidance, kept separate (append-only)
  notes_YYYY-MM-DD.md             optional narrative per session
```

Metrics use one long-format schema for every sector — `metric,value,unit,period,source` —
so a bank (NIM, CASA, GNPA) and a SaaS company (NRR, gross margin) share one pipeline; only
the sector's metric-key set differs. Without files, return the same dossier inline.

## Progressive reference (load only what the step needs)

| File | Load when |
|---|---|
| `references/data-sources.md` | Fetching anything: Screener pull, NSE/BSE filing discovery, PDF extraction, US-stock sources |
| `references/metrics.md` | Writing metrics: full metric-key catalog per sector + normalization rules |
| `references/analysis.md` | Scoring hypotheses, writing the assessment, capturing projections, or sanity-checking headline numbers |
| `scripts/screener_pull.py` | Pulling an Indian stock's fundamentals from Screener.in |

## Decision outputs (what the user reads)

- **Assessment**: stance ∈ `deep-value | quality-at-fair-price |
  fundamentals-ahead-of-price | turnaround-unproven | priced-for-perfection |
  expensive-momentum | avoid`; conviction ∈ `high | medium | low`; action ∈
  `accumulate | add-on-dips | hold | wait | avoid`; plus the four free-text lenses and a
  one-sentence headline.
- **Hypothesis scoreboard**: each thesis with its latest verdict and check history — the
  early-warning system for a thesis quietly breaking.
- **Metric snapshot**: the sector's vitals with exact periods and sources (and trend lines
  across dated snapshots on repeat visits).
- **Projections vs delivery**: management's own targets, checkable against later actuals —
  a management-credibility signal.
