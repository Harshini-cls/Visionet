"""Turns a prediction into likely causes + preventive suggestions.
Rule-based on purpose: transparent, explainable, no API key needed."""
from config import FIT_CATEGORIES, LABELS

CAUSES = {"size": "Size mismatch", "quality": "Poor quality", "mismatch": "Misleading description",
          "damage": "Damaged product", "wardrobing": "Wardrobing"}
clip = lambda v, a=0.0, b=1.0: max(a, min(b, v))

def cause_scores(o):
    fit = o["category"] in FIT_CATEGORIES
    return {
        "size": (0.5 * clip(abs(o["size_diff"]) / 2) + 0.5 * clip(o["size_complaints_pct"] / 40)) if fit else 0.0,
        "quality": 0.6 * clip(o["quality_complaints_pct"] / 30) + 0.4 * clip((4.2 - o["review_rating"]) / 2),
        "mismatch": clip(o["desc_mismatch"] / 0.6),
        "damage": clip(o["carrier_damage_rate"] / 0.15),
        "wardrobing": 0.5 * clip(o["cust_return_rate"] / 0.5) + 0.3 * (o["avg_days_to_return"] <= 5)
                      + 0.2 * (o["price"] >= 3000),
    }

# action text, owner, what-if patch (None = cannot be simulated honestly)
ACTIONS = {
    "size": ("Show a checkout size nudge with the size most buyers kept, and link the size guide.", "Product / UX",
             lambda o: {"size_diff": 0, "size_complaints_pct": round(o["size_complaints_pct"] * .6, 1)}),
    "quality": ("Flag this product for supplier and quality review. Add a pre-dispatch QC check.", "Category / Quality",
                lambda o: {"quality_complaints_pct": round(o["quality_complaints_pct"] * .5, 1)}),
    "mismatch": ("Fix the listing: add real photos, exact colour, material and measurements.", "Listing manager",
                 lambda o: {"desc_mismatch": round(o["desc_mismatch"] * .4, 3)}),
    "damage": ("Alert logistics: reinforce packaging or switch carrier for this route.", "Logistics",
               lambda o: {"carrier_damage_rate": round(o["carrier_damage_rate"] * .3, 3)}),
    "wardrobing": ("Offer exchange or store credit instead of refund. Human review before any restriction.",
                   "Support / Policy", None),
}

def band(p):
    return "Low" if p < .35 else "Medium" if p < .6 else "High"

def explain(o, prob, imp, mean, std, row):
    scores = cause_scores(o)
    total = sum(scores.values()) or 1
    causes = sorted([{"key": k, "label": CAUSES[k], "score": round(v, 3), "share": round(v / total * 100)}
                     for k, v in scores.items()], key=lambda c: -c["score"])
    # per-order factor impact = global importance x how unusual this value is (approximation)
    factors = [{"feature": f, "label": LABELS[f], "impact": round(w * clip((row[f] - mean[f]) / std[f], -3, 3) * 100, 1)}
               for f, w in imp.items()]
    factors = sorted(factors, key=lambda x: -abs(x["impact"]))[:5]
    b = band(prob)
    sug = []
    if b == "Low":
        sug.append({"title": "No action needed", "text": "Risk is low. Process normally and keep monitoring.",
                    "owner": "-", "patch": None, "priority": "Low"})
    else:
        for c in causes[:3]:
            if c["score"] < 0.25:
                continue
            text, owner, patch = ACTIONS[c["key"]]
            sug.append({"title": c["label"], "text": text, "owner": owner, "patch": patch(o) if patch else None,
                        "priority": "High" if c["score"] >= .6 else "Medium"})
        if b == "High":
            sug.append({"title": "High-risk order", "priority": "High", "owner": "Support / Policy", "patch": None,
                        "text": "Send to a human reviewer. Prefer a soft nudge over blocking the customer."})
        if not sug:
            sug.append({"title": "Monitor", "priority": "Medium", "owner": "Support", "patch": None,
                        "text": "Risk is elevated but no single cause stands out. Review customer and product history."})
    cost = round(prob * (120 + 0.08 * o["price"]))  # assumption: Rs 120 handling + 8% of price
    return {"probability": round(prob, 4), "band": b, "causes": causes, "factors": factors,
            "suggestions": sug, "cost_at_risk": cost}
