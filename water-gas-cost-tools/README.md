# Water & Gas Cost Tools

Work out what water, gas and heating actually cost: price a monthly
water bill under a ladder tariff including sewage and resource fees,
cost natural gas on its own ladder, see what a dripping tap wastes
per month, price an area-based heating season by the day, estimate
gas-boiler heating from floor area, and cost a single shower
(water + the gas to heat it). Pure Python stdlib, no network. All
tariffs are inputs you supply — ladder thresholds, sewage fees and
heating rates vary by city and meter type, so pass your local
numbers in; nothing here assumes a live tariff.

- `tiered_bill(amount, tiers)` — 25 t on a 20@2.8 / 30@4.2 / above@5.6 ladder = 77.0 yuan, with breakdown
- `water_bill(tons, tiers, sewage_per_ton, resource_per_ton)` — 25 t + sewage 1.2/t = 107.0 yuan total
- `gas_bill(cubic_meters, tiers)` — 120 m³ on 100@2.6 / above@3.1 = 322.0 yuan
- `leak_cost(drips_per_minute, price_per_ton)` — one drip per second ≈ 0.648 t/month
- `heating_cost(area_m2, rate, months)` + `heating_per_day(...)` — 100 m² @5.5/m²·month × 4 = 2200.0 yuan
- `boiler_gas_cost(...)` — 100 m², 60 W/m², 12 h/day, 30 days @2.8/m³ = 240 m³, 672.0 yuan
- `shower_cost(liters, cold_c, hot_c, ...)` — 60 L shower, 10→40 °C ≈ 0.93 yuan
- `compare_tiers(amount, tiers_a, tiers_b)` — same usage under two ladders

Run tests: `python3 -m unittest`
