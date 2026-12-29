# Contributing

Thanks for helping pond farmers keep honest numbers.

1. Fork the repo and create a branch.
2. Keep the tool offline and dependency-free (Python standard library only).
3. Add or update tests in `tests/` for every behaviour change.
4. Run `python -m pytest -q` and the example CLI before opening a PR.
5. Never commit real farm, phone, or financial data — examples must be fictional.

Species-specific thresholds belong in CSV columns or CLI flags supplied by the
farmer, not hard-coded claims in the engine.
