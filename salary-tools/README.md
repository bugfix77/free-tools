# Salary Tools

Work out what a salary actually pays: employee social-insurance and
housing-fund contributions from your own base and rates, monthly
take-home pay under cumulative individual-income-tax withholding,
year-end bonus taxed separately vs merged into annual income, the
effective hourly wage behind a monthly salary, and how many months
a raise takes to repay a one-off cost. Pure Python stdlib, no
network. Rates and bases are inputs you supply — they vary by city
and employer, so pass your local numbers in; nothing here assumes a
live local rule. Not tax advice: check your payslip.

- `net_pay(gross, insurance_base, rates, extra_deductions, month_index)` — 15000 gross, base 15000, rates 8%/2%/0.5%/7%, 1000 extra deduction, month 6 = insurance 2625, tax 348.75, net 12026.25
- `social_insurance(base, rates)` — per-item employee contributions and total
- `cumulative_tax(taxable)` / `monthly_withholding(month, taxable)` — 7-tier cumulative withholding (month 4 on 10000/month = 580)
- `annual_bonus_tax_separate(bonus)` — 30000 bonus = 900 tax
- `compare_bonus_methods(annual_taxable, bonus)` — separate vs merged, cheaper one and saving (120000 + 30000: separate 900 vs merged 3600, saving 2700)
- `hourly_wage(monthly_net)` — 12026.25 net = 69.12/hour at 21.75 days × 8h
- `raise_break_even_months(raise, cost)` — 500/month raise repays a 3000 cost in 6 months

Run tests: `python3 -m unittest`
