# price-tools — unit-price comparison & discount math

Compare offers fairly: normalize any pack size to price per 500g (per 斤),
compute discount rates, and apply 满减 coupons. Stdlib only, every function tested.

## Usage
```bash
python price_tools.py compare < offers.csv   # columns: name,price,qty,unit
python -m unittest test_price_tools.py -v
```

Example: a 250g box at 35.9 → 71.8 per 500g; a 1斤 pack at 68 → 68 per 500g (cheaper).

By 77 Studio — Fixed · Tested · Explained. Need a custom price-monitoring or
data-cleaning script? See the services section in the repo README.
