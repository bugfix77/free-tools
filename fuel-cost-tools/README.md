# Fuel Cost Tools

Work out what a fuel-price adjustment means for your wallet: convert a
yuan-per-tonne adjustment to yuan per litre, price a fill, compare
filling now vs waiting for an announced change, estimate monthly fuel
cost, and check how far a detour to a cheaper station can be before it
stops paying. Pure Python stdlib, no network. All prices are inputs
you supply; density factors (gasoline 1355 L/tonne, diesel 1190
L/tonne) are standard approximations — official retail adjustments
may differ slightly.

- `adjustment_per_litre(adjustment_yuan_per_tonne, fuel)` — e.g. a 330 yuan/tonne gasoline cut = -0.244 yuan/L
- `tank_cost(litres, price_per_litre)` — 50 L at 7.50 = 375.0
- `adjustment_saving(litres, adjustment, fuel)` — saving on one fill after an adjustment
- `monthly_fuel_cost(km, litres_per_100km, price)` — monthly litres and cost
- `detour_break_even(fill, gap, consumption, cheap_price)` — max worthwhile detour km
- `wait_or_fill_now(litres, price_now, adjustment, fuel)` — fill now vs after the change

Run tests: `python3 -m unittest`
