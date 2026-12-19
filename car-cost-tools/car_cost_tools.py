"""Car running-cost tools: fuel vs EV, per-km cost, maintenance, depreciation."""
def fuel_cost_per_100km(consumption_l_per_100km, price_per_l):
    return round(consumption_l_per_100km * price_per_l, 2)
def ev_cost_per_100km(kwh_per_100km, price_per_kwh):
    return round(kwh_per_100km * price_per_kwh, 2)
def annual_running_cost(annual_km, cost_per_100km):
    return round(annual_km / 100 * cost_per_100km, 2)
def total_cost_per_km(annual_km, energy_cost_annual, insurance, maintenance, parking_tolls=0):
    total = energy_cost_annual + insurance + maintenance + parking_tolls
    return {"total_annual": round(total,2), "per_km": round(total/annual_km,3) if annual_km else None}
def depreciation(purchase_price, years, residual_rate=0.45):
    residual = purchase_price * residual_rate
    return {"residual_value": round(residual,2), "total_depreciation": round(purchase_price-residual,2), "per_year": round((purchase_price-residual)/years,2)}
def compare_fuel_vs_ev(annual_km, l_per_100km, fuel_price, kwh_per_100km, elec_price):
    f = annual_running_cost(annual_km, fuel_cost_per_100km(l_per_100km, fuel_price))
    e = annual_running_cost(annual_km, ev_cost_per_100km(kwh_per_100km, elec_price))
    return {"fuel_annual": f, "ev_annual": e, "saving_ev": round(f-e,2)}
def maintenance_schedule(annual_km, minor_cost=600, minor_interval_km=10000, major_cost=1800, major_interval_km=40000):
    minors = annual_km // minor_interval_km
    majors = annual_km // major_interval_km
    return {"minor_count": int(minors), "major_count": int(majors), "annual_estimate": round(minors*minor_cost + majors*major_cost,2)}
def breakeven_km(price_diff, saving_per_km):
    if saving_per_km <= 0: return None
    return round(price_diff / saving_per_km, 0)
