# money-calc-tools

Money calculators for everyday finance math. Stdlib only, every function
covered by tests. All prices and rates are inputs you supply — nothing
fetches live market data, and nothing here is investment advice.

- `london_gold_to_cny_per_gram(usd_per_ounce, usd_cny_rate)` — London gold
  USD/troy oz → CNY/gram (1 troy oz = 31.1034768 g)
- `gold_premium(brand, raw)` / `gold_cost(grams, price)` /
  `recycle_discount(raw, recycle)` — jewellery premium, total cost,
  buy-back discount vs raw price
- `fx_cost(amount, bank_sell_rate)` / `fx_spread_cost(amount, parity,
  bank_sell)` / `fx_move_impact(amount, rate, move_pct)` — currency
  conversion cost, spread vs central parity, and rate-move impact
- `pension_tax_saving(contribution, marginal_rate_pct)` — China personal
  pension: deduction saved now vs 3% withdrawal tax on principal
- `hourly_wage(monthly_salary, weekly_hours)` — salary → hourly wage

Run tests: `python3 -m unittest test_money_calc_tools`
