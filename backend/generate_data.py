"""Creates a SYNTHETIC orders dataset so the project runs end to end.
Replace data/orders.csv with a real dataset later (see README)."""
import numpy as np, pandas as pd
from config import DATA_CSV, CATEGORIES, FIT_CATEGORIES

def make(n=8000, seed=42):
    r = np.random.default_rng(seed)
    cat = r.choice(CATEGORIES, n, p=[.4, .25, .2, .15])
    fit = np.isin(cat, list(FIT_CATEGORIES))
    base = {"Apparel": 1200, "Footwear": 2200, "Electronics": 9000, "Home": 1800}
    price = np.round(np.array([base[c] for c in cat]) * r.lognormal(0, .5, n), -1)
    size_diff = np.where(fit, r.choice([-2, -1, 0, 1, 2], n, p=[.05, .2, .5, .2, .05]), 0)
    d = pd.DataFrame({
        "category": cat, "price": price,
        "discount_pct": r.choice([0, 10, 20, 30, 50], n, p=[.35, .25, .2, .1, .1]),
        "size_diff": size_diff,
        "product_return_rate": np.round(r.beta(2, 9, n), 3),
        "review_rating": np.round(np.clip(r.normal(4.0, .6, n), 1, 5), 1),
        "size_complaints_pct": np.round(np.where(fit, r.beta(1.5, 7, n) * 100, r.beta(1, 30, n) * 100), 1),
        "quality_complaints_pct": np.round(r.beta(1.5, 10, n) * 100, 1),
        "desc_mismatch": np.round(r.beta(2, 6, n), 3),
        "cust_return_rate": np.round(r.beta(1.2, 6, n), 3),
        "cust_orders": r.poisson(6, n) + 1,
        "avg_days_to_return": np.round(r.uniform(1, 20, n), 1),
        "carrier_damage_rate": np.round(r.beta(1.2, 25, n), 3),
    })
    wardrobe = (d.cust_return_rate > .3) & (d.avg_days_to_return < 5) & (d.price > 1500)
    z = (-4.1 + 3.0 * d.product_return_rate + 0.8 * d.size_diff.abs() * fit
         + 0.03 * d.size_complaints_pct * fit + 0.03 * d.quality_complaints_pct
         - 0.35 * (d.review_rating - 4) + 2.2 * d.desc_mismatch + 3.0 * d.cust_return_rate
         + 6 * d.carrier_damage_rate + 0.008 * d.discount_pct + 0.8 * wardrobe
         + r.normal(0, .5, n))
    d["returned"] = (r.random(n) < 1 / (1 + np.exp(-z))).astype(int)
    return d

if __name__ == "__main__":
    DATA_CSV.parent.mkdir(exist_ok=True)
    df = make(); df.to_csv(DATA_CSV, index=False)
    print(f"Saved {len(df)} rows to {DATA_CSV}; return rate = {df.returned.mean():.1%}")
