"""
Model training: XGBoost risk classifier + LSTM drift detector.
Run once to produce saved model artifacts.
"""
import pathlib, joblib, json, numpy as np, pandas as pd
import torch, torch.nn as nn
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report
from xgboost import XGBClassifier

BASE = pathlib.Path(__file__).parent.parent
DATA_PATH  = BASE / "data" / "training_data.csv"
MODEL_PATH = BASE / "models" / "xgb_risk.joblib"
ENC_PATH   = BASE / "models" / "label_encoder.joblib"
LSTM_PATH  = BASE / "models" / "lstm_drift.pt"

FEATURES = [
    "gas_ppm", "gas_rate_of_change",
    "permit_active", "permit_type_enc",
    "permit_distance_m", "maintenance_active",
    "shift_change_proximity_minutes",
]

# ─── XGBoost ─────────────────────────────────────────────────────────────────

class CustomPermitEncoder:
    def __init__(self, order):
        self.order = order
        self.classes_ = np.array(order)

    def transform(self, X):
        if isinstance(X, str):
            return self.order.index(X) if X in self.order else 0
        return np.array([self.order.index(x) if x in self.order else 0 for x in X])

    def inverse_transform(self, y):
        if np.isscalar(y):
            idx = int(y)
            return self.order[idx] if 0 <= idx < len(self.order) else self.order[0]
        return np.array([self.order[idx] if 0 <= idx < len(self.order) else self.order[0] for idx in y])


def train_xgb():
    df = pd.read_csv(DATA_PATH)
    pe = CustomPermitEncoder(["none", "hot_work", "confined_space", "electrical"])
    df["permit_type_enc"] = pe.transform(df["permit_type"])
    df["permit_active"]   = df["permit_active"].astype(int)
    df["maintenance_active"] = df["maintenance_active"].astype(int)

    le = LabelEncoder().fit(["safe", "warning", "critical"])
    y  = le.transform(df["label"])
    X  = df[FEATURES].values

    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    clf = XGBClassifier(
        n_estimators=350, max_depth=6, learning_rate=0.08,
        subsample=0.85, colsample_bytree=0.85,
        use_label_encoder=False, eval_metric="mlogloss",
        random_state=42, n_jobs=-1,
    )
    clf.fit(X_tr, y_tr, eval_set=[(X_te, y_te)], verbose=False)

    preds = clf.predict(X_te)
    print("[Train] XGBoost report:")
    print(classification_report(y_te, preds, target_names=le.classes_))

    fi_df = pd.DataFrame({
        "Feature": FEATURES,
        "Importance": clf.feature_importances_
    }).sort_values(by="Importance", ascending=False)
    print("\n[Train] Feature Importances:")
    print(fi_df.to_string(index=False))
    print()

    joblib.dump(clf, MODEL_PATH)
    joblib.dump({"label_encoder": le, "permit_encoder": pe}, ENC_PATH)
    print(f"[Train] XGBoost saved → {MODEL_PATH}")

    fi = dict(zip(FEATURES, clf.feature_importances_.tolist()))
    with open(BASE / "models" / "feature_importance.json", "w") as f:
        json.dump(fi, f, indent=2)

    return clf, le, pe


# ─── LSTM drift detector ──────────────────────────────────────────────────────

from models.train_lstm import SEQ_LEN, DriftLSTM, train_lstm


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(BASE))
    pathlib.Path(BASE / "models").mkdir(exist_ok=True)

    if not DATA_PATH.exists():
        from data.generate_data import generate_dataset, generate_incidents
        generate_dataset()
        generate_incidents()

    train_xgb()
    train_lstm()
    print("[Train] All models ready.")
