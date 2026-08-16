# The intelligence layer: hypotheses, assessments, projections, and traps

This is what turns fetched data into decisions. Three artifacts, strictly separated:
**hypotheses** (is my thesis holding?), **projections** (what does management promise?),
and the **assessment** (what should a 1–4 year holder do?).

## 1. Hypothesis tracking

Every tracked stock carries explicit, falsifiable theses in `hypotheses.json`:

```json
{
  "stock": "<slug>",
  "hypotheses": [
    {
      "id": "aum-growth",
      "statement": "AUM compounds ≥ 20% without credit-cost blowout",
      "rationale": "Why this matters to the thesis",
      "metricKey": "aum_growth",
      "direction": "above",
      "target": 20,
      "created": "YYYY-MM-DD",
      "checks": [
        { "date": "YYYY-MM-DD", "value": 22, "verdict": "on-track", "note": "one line of evidence" }
      ]
    }
  ]
}
```

- Where possible, bind a hypothesis to a `metricKey` + `direction` (`above|below|between`)
  + `target` so it is mechanically checkable against the latest snapshot. Qualitative
  hypotheses are fine too — they just need honest manual verdicts.
- On every update, **append** a check (never edit past checks). Verdict guide:
  - `on-track` — metric satisfies the target/direction and the story holds
  - `at-risk` — drifting the wrong way or close to breaking
  - `broken` — thesis invalidated
  - `met` — played out; close it
  - `pending` — no data yet to judge
- The check history is the early-warning system: a thesis rarely breaks in one quarter —
  it drifts through `at-risk` first. Read the trajectory, not just the latest verdict.

## 2. The assessment — the investment bottom line

Required for **every stock, every full update**. Append-only `assessment_YYYY-MM-DD.json`:

```json
{
  "date": "YYYY-MM-DD",
  "stance": "<one of the seven stances>",
  "label": "<one punchy sentence — the headline>",
  "conviction": "high|medium|low",
  "action": "accumulate|add-on-dips|hold|wait|avoid",
  "fundamentals": "<business quality / earnings / asset-quality read>",
  "valuation": "<cheap/fair/expensive vs the story — is the move already in the price?>",
  "technicals": "<where price sits in its 52w range; how much of the rally is in>",
  "bottomLine": "<what a 1-4yr investor should actually do, and why>"
}
```

### The stance taxonomy (pick exactly one)

| Stance | Meaning |
|---|---|
| `deep-value` | Trades well below intrinsic worth; margin of safety on assets/earnings |
| `quality-at-fair-price` | Good business at a reasonable multiple; not over-paid yet |
| `fundamentals-ahead-of-price` | Business improving faster than the price (a setup) |
| `turnaround-unproven` | Recovery bet; earnings haven't confirmed; payoff hinges on proof |
| `priced-for-perfection` | Strong business, but valuation already discounts the good news |
| `expensive-momentum` | Big run, rich multiple; high reward but real derating/unwind risk |
| `avoid` | Weak fundamentals or no edge at the current price |

### The four lenses are the discipline

Always weigh fundamentals **against** price. A stock can be a great business AND a poor
buy (priced-for-perfection), or a weak business now AND a good setup (deep-value /
fundamentals-ahead-of-price). Ground the price lens in the **52-week range**
(`(cmp − low_52w) / (high_52w − low_52w)` — "% of 52-week range"). Be decisive: the reader
wants a verdict, not a list of considerations.

## 3. Management projections — kept separate, verbatim

`projections_YYYY-MM-DD.json` contains **only** statements by company management or an
official company/exchange filing:

```json
{
  "date": "YYYY-MM-DD",
  "summary": "Optional factual summary of management's disclosed outlook.",
  "sources": [{ "title": "Q4 FY26 earnings call transcript", "url": "https://...", "published": "YYYY-MM-DD" }],
  "projections": [
    { "label": "Advances growth", "period": "FY27", "target": "18-20%",
      "kind": "guidance", "detail": "Management's qualifications and basis.", "sourceIndex": 0 }
  ]
}
```

Rules:
- Keep the company's displayed range/wording as a string (`22–25%`, `₹650 Cr`) — never
  replace with a midpoint; ranges and qualifiers are information.
- `kind`: **guidance** = a forecast for a defined period; **target** = an intended
  milestone; **outlook** = directional commentary; **order-book** = awarded business
  visibility (NOT a revenue forecast).
- Never add analyst consensus, and never derive a forecast from historical growth.
- If management explicitly declines guidance, record only what it did disclose — do not
  infer the missing forecast.
- On later updates, projections become checkable promises: compare delivered actuals to
  prior guidance as a management-credibility signal.

## 4. The distortion-trap checklist

Run this before trusting any headline growth/valuation number. Each trap below burned a
real analysis at least once:

- **Base artefacts in TTM profit growth.** A prior-year one-off (demerger gain, asset
  sale, revaluation) makes the screener's "-40% profit growth" meaningless. Strip the
  one-off; read underlying segment results.
- **Non-comparable revenue across a tax/regime change.** When excise/duty structures
  change mid-year, gross revenue is not YoY-comparable — store the company's net-of-tax
  figure and say why.
- **Minority leakage.** In a part-owned subsidiary's growth story, consolidated PAT
  overstates what accrues to shareholders — compute owner EPS, not consolidated profit.
- **Acquisition-aided growth.** Separate organic (constant-currency if relevant) from
  acquired growth; acquisition D&A and one-time costs depress reported PAT without
  saying anything about the core.
- **Non-cash revaluations in the bottom line.** Stake mark-ups/mark-downs distort net
  income and P/E — read the operating line.
- **Seasonally strong quarters annualised.** A Q4 ROA of 1.8% is not the year's 1.6% —
  keep both, labelled.
- **Structurally weird tax rates.** Unrelieved subsidiary losses can push effective tax
  far above statutory; PAT then recovers faster than PBT as subsidiaries turn. Understand
  the mechanics before extrapolating.
- **Optically depressed return ratios.** Net cash piles and low-margin acquired revenue
  depress ROCE/ROE below the core economics; a company-disclosed ROIC may be truer.
- **Margin bases that differ.** Company-reported full-year EBITDA margin ≠ aggregator
  quarterly OPM. Never chart them as one series.
- **Pricing-vs-volume decomposition.** A profit surge on a pricing year overstates the
  run-rate; check volume growth separately.
- **External clocks.** Tariff windows, treaty expiries, regulatory determinations — some
  theses have calendar deadlines; check them every update before reading the guidance.

## 5. Notes and fact/judgment boundary

- Each session may add a short dated `notes_YYYY-MM-DD.md`: what changed, anything from
  the concall worth remembering, changes to conviction.
- **Fact-only refresh mode**: when asked to refresh data without approval to change
  conclusions, write new metrics and projections snapshots only. Do not edit assessments,
  hypotheses, or prior notes. New numbers are evidence, not automatic conclusions.
