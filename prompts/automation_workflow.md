# Automation workflow — weekly pond audit

1. **Collect (daily, 2 minutes):** append one row per pond to `logs.csv` —
   feed kg and cost, mortality count, and a sample average weight at least
   every two weeks.
2. **Audit (weekly):**
   `python -m pond_fcr_guard batches.csv logs.csv --lang bn`
3. **Act on flags:**
   - `HIGH_FCR` — re-check feed records and sample weights first; then review
     feeding practice with your fisheries officer.
   - `MORTALITY_SPIKE_DAY` — record what changed that day (weather, water,
     new feed lot) in your notebook and seek professional advice if it repeats.
   - `FEED_STOCK_EXPIRED` / `FEED_EXPIRING_SOON` — plan the next feed purchase
     so stock is used before expiry; do not stockpile beyond the expiry date.
   - `LOSS_AT_EXPECTED_PRICE` — your break-even is above the price you
     expect; decide early whether to grow to a larger size, cut costs, or
     harvest sooner. The tool shows the maths; the decision is yours.
4. **Before harvest:** run with `--format json` and keep the report with the
   batch record so the next cycle starts from real numbers.
5. **In CI / cron:** add `--strict` so an AT_RISK batch fails the job and
   notifies you instead of passing silently.
