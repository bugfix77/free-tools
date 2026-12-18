# Electricity Cost Tools

Work out what your electricity actually costs: price a monthly bill
under a tiered (ladder) tariff with a per-tier breakdown, cost any
appliance by the hour or month, estimate peak-to-valley shifting
savings, compare EV charging against a fuel car per 100 km, and
check how fast an efficiency upgrade pays back its price premium.
Pure Python stdlib, no network. All tariffs are inputs you supply —
ladder thresholds and prices vary by city and meter type, so pass
your local numbers in; nothing here assumes a live tariff.

- `tiered_bill(kwh, tiers)` — e.g. 500 kWh on a 240@0.55 / 400@0.60 / above@0.85 ladder = 313.0 yuan, with breakdown
- `appliance_monthly_cost(watts, hours_per_day, days, price)` — 1500W, 3h/day, 30 days @0.60 = 135 kWh, 81.0 yuan
- `appliance_hourly_cost(watts, price)` — cost of one hour of runtime
- `peak_valley_saving(kwh, peak, valley)` — monthly saving from shifting usage to valley hours
- `ev_charge_cost(kwh, price, efficiency)` — kWh drawn and cost to charge, accounting for charging losses
- `ev_vs_fuel_per_100km(...)` — EV vs fuel-car energy cost per 100 km
- `monthly_saving_from_efficiency(old_w, new_w, ...)` + `payback_months(premium, saving)` — upgrade payback

Run tests: `python3 -m unittest`
