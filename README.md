<p align="center">
  <img src="assets/banner.svg" alt="Pond FCR Guard banner" width="100%">
</p>

<h1 align="center">Pond FCR Guard</h1>

<p align="center"><strong>Know your true cost per kg before harvest day — offline pond batch audit for Bangladesh fish farmers.</strong></p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License: MIT">
  <img src="https://img.shields.io/github/actions/workflow/status/abusamet/pond-fcr-guard/ci.yml?branch=main&label=CI" alt="CI">
  <img src="https://img.shields.io/badge/version-0.1.0-blue" alt="Version 0.1.0">
  <img src="https://img.shields.io/badge/python-3.9%2B-yellow" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/PRs-welcome-brightgreen" alt="PRs Welcome">
</p>

## Why This Exists

Feed is the biggest cost in pond aquaculture, and its price keeps moving.
Many farmers only learn their real cost per kilogram on harvest day — when it
is too late to change anything. The numbers needed to know earlier already
exist in the farm notebook: how many fish were stocked, how much feed went
in, how many died, and what a sample fish weighs today.

Pond FCR Guard turns those notebook rows into an honest weekly audit:
survival, biomass, feed conversion ratio (FCR), break-even price per kg, and
margin at the price *you* expect — plus early warnings for mortality spikes,
over- or under-feeding against *your own* target rate, and feed stock that
will expire before it is used. It runs fully offline from two CSV files, with
reports in English or Bangla. No account, no network, no invented prices.

## Key Features

- **Per-batch verdict** — `OK`, `WATCH`, `AT_RISK`, or `HARVEST_READY`.
- **True unit economics** — FCR, total cost, break-even Tk/kg, margin and
  projected profit at your expected price.
- **Survival & biomass** — alive count and biomass from your latest sample
  weight, including partial harvests.
- **Feed-rate check** — last-7-days feeding as % of biomass, compared with
  the target range you set per batch.
- **Feed-stock guard** — expired stock, expiry within 7 days, stock that
  expires before it runs out, and estimated days of feed left.
- **Growth projection** — average daily gain from your samples and the
  projected date your fish reach target weight.
- **Record-integrity flags** — duplicate or future log rows, unknown batch
  IDs, missing feed cost, stale or dropping sample weights, harvests with no
  sale record, negative alive counts.
- **EN/BN reports** — text, JSON, or CSV; `--strict` exits non-zero when any
  batch is `AT_RISK`, so cron/CI can alert you.

## Architecture

<p align="center">
  <img src="assets/architecture.svg" alt="Pond FCR Guard architecture" width="100%">
</p>

```text
batches.csv ─┐
             ├─> audit engine (pond_fcr_guard/core.py) ─> verdicts + flags
logs.csv ────┘        FCR · survival · break-even          │
                                                           v
                                              EN/BN text · JSON · CSV report
```

- `pond_fcr_guard/core.py` — parsing and all calculations (stdlib only).
- `pond_fcr_guard/report.py` — English/Bangla text and CSV rendering.
- `pond_fcr_guard/cli.py` — command-line interface.
- `tests/` — 23 tests covering maths, flags, verdicts, and the CLI.
- `prompts/` — ready-to-use agent system prompt and weekly automation workflow.
- `examples/` — fictional example data (never real farm records).

## Quick Start

Requires Python 3.9+. No third-party dependencies.

```bash
git clone https://github.com/abusamet/pond-fcr-guard.git
cd pond-fcr-guard
python -m pond_fcr_guard examples/batches.csv examples/logs.csv --as-of 2026-12-29
```

Output (verified against the bundled fictional examples):

```text
Pond FCR Guard report (As of: 2026-12-29)

Batch B-101 [Pond-1/Pangas (fictional example)] Verdict: OK
  Alive: 9,858  Survival: 98.58%  Biomass kg: 6,900.60  Feed kg: 8,760.00  FCR: 1.31
  Break-even Tk/kg: 90.66  Margin Tk/kg: 89.34  Flags: none
Batch B-102 [Pond-2/Tilapia (fictional example)] Verdict: AT_RISK
  Alive: 7,860  Survival: 98.25%  Biomass kg: 3,222.60  Feed kg: 3,390.00  FCR: 1.09
  Break-even Tk/kg: 83.29  Margin Tk/kg: 76.71  Flags: FEED_EXPIRES_BEFORE_STOCK_ENDS, FEED_RATE_BELOW_TARGET, FEED_STOCK_EXPIRED, TARGET_WEIGHT_REACHED

Summary: batches=2 at_risk=1 harvest_ready=0 biomass_kg=10,123.20 feed_kg=12,150.00 cost_tk=894,000.00
```

Bangla report, JSON, CSV, and strict mode:

```bash
python -m pond_fcr_guard examples/batches.csv examples/logs.csv --as-of 2026-12-29 --lang bn
python -m pond_fcr_guard examples/batches.csv examples/logs.csv --format json
python -m pond_fcr_guard examples/batches.csv examples/logs.csv --format csv
python -m pond_fcr_guard batches.csv logs.csv --strict --max-fcr 1.8
```

Run the tests:

```bash
pip install pytest
python -m pytest -q
```

### Your own data

`batches.csv` — one row per stocked batch:

```csv
batch_id,pond,species,stocked_on,stocked_count,initial_avg_weight_g,fingerling_cost_tk,other_cost_tk,target_avg_weight_g,expected_price_tk_per_kg,feed_stock_kg,feed_expiry_on,target_feed_rate_min_pct,target_feed_rate_max_pct
```

`logs.csv` — one row per day (or per event) per batch; leave unused fields `0`:

```csv
batch_id,date,feed_kg,feed_cost_tk,mortality_count,sample_avg_weight_g,harvest_kg,harvest_count,sale_tk
```

Every threshold that depends on species or farm practice — target feed rate,
acceptable FCR (`--max-fcr`), mortality-spike sensitivity — is supplied by
you. The tool calculates; it does not prescribe.

## Agentic Prompts & Automation

- [`prompts/system_agent.md`](prompts/system_agent.md) — a system prompt for
  an AI assistant that turns Bangla/Banglish/English farm notes into clean CSV
  rows and explains flags in plain language, without inventing numbers or
  giving veterinary advice.
- [`prompts/automation_workflow.md`](prompts/automation_workflow.md) — a
  weekly collect → audit → act workflow, including `--strict` in cron/CI.

## Honest Limitations

- Biomass is an estimate from your sample average weight; a biased sample
  means a biased FCR and break-even.
- The growth projection is a straight line from past samples — real growth
  slows and varies with season, water, and feed.
- This is a record-keeping and arithmetic tool, not veterinary, water-quality,
  or investment advice. For disease or water problems, contact your upazila
  fisheries office or a qualified aquaculture professional.
- Not published on PyPI; install from source as shown above.

## Roadmap

- Optional water-quality log columns (temperature, pH, dissolved oxygen)
  with farmer-set alert ranges.
- Multi-cycle comparison: this batch vs your previous batch in the same pond.
- Bangla-digit CSV input support.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Keep it offline and dependency-free,
add tests for behaviour changes, and never commit real farm data.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Abu Samet Ibna Haque.
