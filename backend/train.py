"""Trains the Random Forest and saves model.joblib"""
import joblib, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, precision_score, recall_score, f1_score
from config import DATA_CSV, MODEL_PATH, CATEGORIES, FEATURES

def load():
    df = pd.read_csv(DATA_CSV)
    df["category_code"] = df["category"].map({c: i for i, c in enumerate(CATEGORIES)}).fillna(0)
    return df

def train():
    df = load()
    X, y = df[FEATURES], df["returned"]
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=.25, stratify=y, random_state=7)
    rf = RandomForestClassifier(n_estimators=250, min_samples_leaf=8, class_weight="balanced_subsample",
                                n_jobs=-1, random_state=7).fit(Xtr, ytr)
    p = rf.predict_proba(Xte)[:, 1]; pred = (p >= .5).astype(int)
    m = {"roc_auc": roc_auc_score(yte, p), "precision": precision_score(yte, pred),
         "recall": recall_score(yte, pred), "f1": f1_score(yte, pred)}
    print({k: round(v, 3) for k, v in m.items()})
    joblib.dump({"model": rf, "mean": X.mean().to_dict(), "std": X.std().replace(0, 1).to_dict(),
                 "importance": dict(zip(FEATURES, rf.feature_importances_)), "metrics": m}, MODEL_PATH)
    print("Saved", MODEL_PATH)

if __name__ == "__main__":
    train()
