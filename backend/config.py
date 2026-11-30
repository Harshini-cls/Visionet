from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
DATA_CSV = ROOT / "data" / "orders.csv"
MODEL_PATH = ROOT / "backend" / "model.joblib"
CATEGORIES = ["Apparel", "Footwear", "Electronics", "Home"]
FIT_CATEGORIES = {"Apparel", "Footwear"}
# Features the Random Forest uses. If you use a real dataset (see README),
# map its columns onto these names.
FEATURES = [
    "category_code", "price", "discount_pct", "size_diff",
    "product_return_rate", "review_rating", "size_complaints_pct",
    "quality_complaints_pct", "desc_mismatch", "cust_return_rate",
    "cust_orders", "avg_days_to_return", "carrier_damage_rate",
]
LABELS = {
    "category_code": "Category", "price": "Price", "discount_pct": "Discount",
    "size_diff": "Size vs usual size", "product_return_rate": "Product return rate",
    "review_rating": "Review rating", "size_complaints_pct": "Size complaints in reviews",
    "quality_complaints_pct": "Quality complaints in reviews",
    "desc_mismatch": "Photo/description mismatch", "cust_return_rate": "Customer return rate",
    "cust_orders": "Customer past orders", "avg_days_to_return": "Days to return (history)",
    "carrier_damage_rate": "Carrier damage rate",
}
