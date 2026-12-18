# FX Convert Tools

Work out what converting money actually costs: the parity (central
rate) amount vs the bank sell-rate amount, the spread you pay over
parity, what a 1% rate move does to your total, splitting a
conversion into batches so one day's rate does not decide everything,
and 100-unit quotes such as 100 JPY = x CNY. Pure Python stdlib, no
network. Rates are inputs you supply from your bank's board and the
central parity announcement — nothing here fetches a live rate.
Not financial advice: check your bank's board before converting.

- `convert(amount, rate)` — 10000 USD at parity 6.7060 = 67060.00 CNY; at a bank sell rate of 6.7256 = 67256.00 CNY
- `spread_cost(amount, parity, bank_sell)` — the 196.00 CNY you pay over parity on that 10000 USD
- `swing(amount, rate, pct=1.0)` — a 1% move changes that conversion by 670.60 CNY
- `convert_100_unit(amount, rate_per_100)` — 100000 JPY at 4.1495 per 100 = 4149.50 CNY
- `split_batches(amount, batches)` — 10000 in 3 batches = 3333.33 / 3333.33 / 3333.34
- `reverse_convert(cny, rate)` / `effective_rate(cny_paid, amount_received)` — work backwards from an actual transaction

Run tests: `python3 -m unittest`
