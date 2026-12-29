# Changelog

## v0.1.0 — 2026-12-29

- First public release.
- Offline pond batch audit from two CSVs: alive count, survival, biomass,
  FCR, break-even and margin per kg, projected profit at your expected price.
- Flags: high FCR, mortality spike day, feed rate above/below your target,
  expired or soon-expiring feed stock, stale or missing sample weight,
  sample weight drop, duplicate/future logs, harvest without sale record,
  loss at expected price, target weight reached.
- Average daily gain and projected target-weight date from your samples.
- English and Bangla text reports, JSON and CSV output, `--strict` exit code.
- 23 tests, CI on Python 3.9 / 3.11 / 3.12.
