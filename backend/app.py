from contextlib import asynccontextmanager
import joblib, pandas as pd
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from config import ROOT, MODEL_PATH, DATA_CSV, CATEGORIES, FEATURES
import advisor

state = {}

@asynccontextmanager
async def lifespan(app):
    if not DATA_CSV.exists():
        import generate_data
        DATA_CSV.parent.mkdir(exist_ok=True)
        generate_data.make().to_csv(DATA_CSV, index=False)
    if not MODEL_PATH.exists():
        import train
        train.train()
    state["bundle"] = joblib.load(MODEL_PATH)
    yield

app = FastAPI(title="ReturnIQ", lifespan=lifespan)

class Order(BaseModel):
    category: str = "Apparel"
    price: float = Field(1500, ge=0, le=500000)
    discount_pct: float = Field(0, ge=0, le=90)
    size_diff: int = Field(0, ge=-2, le=2)
    product_return_rate: float = Field(0.1, ge=0, le=1)
    review_rating: float = Field(4.0, ge=1, le=5)
    size_complaints_pct: float = Field(5, ge=0, le=100)
    quality_complaints_pct: float = Field(5, ge=0, le=100)
    desc_mismatch: float = Field(0.1, ge=0, le=1)
    cust_return_rate: float = Field(0.1, ge=0, le=1)
    cust_orders: int = Field(5, ge=0, le=500)
    avg_days_to_return: float = Field(10, ge=0, le=60)
    carrier_damage_rate: float = Field(0.02, ge=0, le=1)

def score(o: dict):
    b = state["bundle"]
    row = dict(o)
    row["category_code"] = CATEGORIES.index(o["category"]) if o["category"] in CATEGORIES else 0
    prob = float(b["model"].predict_proba(pd.DataFrame([row])[FEATURES])[0, 1])
    return advisor.explain(o, prob, b["importance"], b["mean"], b["std"], row)

@app.post("/api/predict")
def predict(order: Order):
    return score(order.model_dump())

@app.get("/api/meta")
def meta():
    return {"metrics": state["bundle"]["metrics"], "categories": CATEGORIES}

@app.get("/api/dashboard")
def dashboard(n: int = 150):
    df = pd.read_csv(DATA_CSV).sample(n, random_state=1).reset_index(drop=True)
    rows, counts = [], {}
    for i, r in df.iterrows():
        o = r.drop("returned").to_dict()
        o["size_diff"] = int(o["size_diff"]); o["cust_orders"] = int(o["cust_orders"])
        res = score(o)
        top = res["causes"][0]["label"] if res["band"] != "Low" else None
        if top:
            counts[top] = counts.get(top, 0) + 1
        rows.append({"id": f"A-{10000 + i}", "category": o["category"], "price": o["price"],
                     "probability": res["probability"], "band": res["band"], "cause": top or "-", "cost": res["cost_at_risk"]})
    return {"kpis": {"scored": len(rows), "high": sum(r["band"] == "High" for r in rows),
                     "at_risk": sum(r["cost"] for r in rows if r["band"] != "Low")},
            "causes": counts, "top_orders": sorted(rows, key=lambda r: -r["probability"])[:10]}

app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True), name="frontend")
