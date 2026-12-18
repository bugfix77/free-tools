# Deposit Compare Tools

Compare term-deposit interest across banks and compute hourly-wage changes when work hours and salary change together. Pure Python stdlib, no network.

- `term_deposit_interest(principal, annual_rate_pct, years)` — simple interest, e.g. 100000 at 1.75% for 3 years = 5250.0
- `compare_rates(principal, years, rates_pct)` — per-bank interest plus best/worst spread in yuan (1.75% vs 1.60% on 100000/3yr = 450.0 spread)
- `hourly_wage(monthly_salary, weekly_hours)` — monthly hours = weekly × 52 / 12
- `workstyle_change(...)` — old/new hourly wage, % change, extra half-days per year (6000/40h → 6500/36h = +20.36% hourly, 52 half-days)

Run tests: `python3 -m unittest`
