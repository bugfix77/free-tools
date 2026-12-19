# Car Cost Tools
Work out what a car really costs to run: fuel vs EV energy cost per 100 km and per year, all-in cost per km (energy + insurance + maintenance + parking/tolls), depreciation over ownership, a simple maintenance schedule estimate, and the break-even mileage where a pricier EV pays back its price gap. Pure Python stdlib, no network. All prices are inputs you supply.
- `fuel_cost_per_100km(8, 7.5)` = 60.0 yuan
- `ev_cost_per_100km(15, 0.6)` = 9.0 yuan (home charging); public charging at 1.5 = 22.5
- `compare_fuel_vs_ev(15000, 8, 7.5, 15, 0.6)` — fuel 9,000/yr vs EV 1,350/yr, saving 7,650
- `total_cost_per_km(15000, 9000, 4000, 1500, 2000)` — 16,500/yr = 1.1 yuan/km
- `depreciation(150000, 5, 0.45)` — residual 67,500, 16,500/yr
- `breakeven_km(20000, 0.5)` = 40,000 km
Run tests: `python3 -m unittest`
