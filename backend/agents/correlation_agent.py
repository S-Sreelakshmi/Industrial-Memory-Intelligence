"""
CorrelationAgent: fuses XGBoost + LSTM scores into a unified risk assessment.
"""
import pathlib, time
import numpy as np
import joblib, torch
import torch.nn as nn
from typing import List, Tuple

BASE = pathlib.Path(__file__).parent.parent

FEATURES = [
    "gas_ppm", "gas_rate_of_change",
    "permit_active", "permit_type_enc",
    "permit_distance_m", "maintenance_active",
    "shift_change_proximity_minutes",
]

SEQ_LEN = 60

class DriftLSTM(nn.Module):
    def __init__(self, input_size=1, hidden=32, layers=2):
        super().__init__()
        self.lstm = nn.LSTM(input_size, hidden, layers, batch_first=True, dropout=0.2)
        self.head  = nn.Sequential(nn.Linear(hidden, 16), nn.ReLU(), nn.Linear(16, 1), nn.Sigmoid())

    def forward(self, x):
        out, _ = self.lstm(x)
        return self.head(out[:, -1, :])


class CorrelationAgent:
    LABEL_NAMES = ["safe", "warning", "critical"]
    PERMIT_ORDER = ["none", "hot_work", "confined_space", "electrical"]

    def __init__(self):
        self._xgb  = None
        self._encs = None
        self._lstm = None
        self._lstm_stats = None

    def _load_models(self):
        xgb_path  = BASE / "models" / "xgb_risk.joblib"
        enc_path  = BASE / "models" / "label_encoder.joblib"
        lstm_path = BASE / "models" / "lstm_drift.pt"

        if not xgb_path.exists():
            raise RuntimeError("Models not found — run python -m models.train_models first")

        self._xgb  = joblib.load(xgb_path)
        self._encs = joblib.load(enc_path)

        ckpt = torch.load(lstm_path, map_location="cpu", weights_only=False)
        model = DriftLSTM()
        model.load_state_dict(ckpt["state"])
        model.eval()
        self._lstm = model
        self._lstm_stats = (ckpt["mean"], ckpt["std"])

    def _ensure_loaded(self):
        if self._xgb is None:
            self._load_models()

    def _encode_permit(self, permit_type: str) -> int:
        try:
            return self.PERMIT_ORDER.index(permit_type)
        except ValueError:
            return 0

    def _build_feature_vector(self, telemetry: dict, registry: dict) -> np.ndarray:
        return np.array([[
            telemetry["gas_ppm"],
            telemetry["gas_rate_of_change"],
            int(registry["permit_active"]),
            self._encode_permit(registry["permit_type"]),
            registry["permit_distance_m"],
            int(registry["maintenance_active"]),
            registry["shift_change_proximity_minutes"],
        ]], dtype=np.float32)

    def _lstm_drift_score(self, ppm_history: List[float]) -> float:
        if len(ppm_history) < 5:
            return 0.0
        # Pad/truncate to SEQ_LEN
        seq = ppm_history[-SEQ_LEN:]
        if len(seq) < SEQ_LEN:
            seq = [seq[0]] * (SEQ_LEN - len(seq)) + seq

        mean, std = self._lstm_stats
        arr = (np.array(seq, dtype=np.float32) - mean) / (std + 1e-8)
        t = torch.tensor(arr[None, :, None])
        with torch.no_grad():
            score = self._lstm(t).item()
        return round(score, 3)

    def _contributing_factors(self, telemetry: dict, registry: dict,
                               xgb_proba: np.ndarray, drift_score: float) -> List[str]:
        factors = []
        gas = telemetry["gas_ppm"]
        roc = telemetry["gas_rate_of_change"]

        if gas > 800:   factors.append("critical_gas_level")
        elif gas > 400: factors.append("elevated_gas_level")

        if roc > 20:    factors.append("rapid_gas_rise")
        elif drift_score > 0.6: factors.append("sustained_gas_drift")

        permit = registry["permit_type"]
        dist   = registry["permit_distance_m"]
        if registry["permit_active"] and permit in ("hot_work", "confined_space") and dist < 30:
            factors.append(f"{permit}_permit_proximity_{int(dist)}m")

        if registry["maintenance_active"] and gas > 300:
            factors.append("maintenance_during_gas_event")

        if registry["shift_change_proximity_minutes"] < 15:
            factors.append("active_shift_changeover")

        return factors or ["nominal_conditions"]

    def assess(self, zone_id: str, telemetry: dict, registry: dict,
               ppm_history: List[float]) -> dict:
        self._ensure_loaded()

        X = self._build_feature_vector(telemetry, registry)
        proba = self._xgb.predict_proba(X)[0]   # [p_safe, p_warning, p_critical]
        xgb_class = int(self._xgb.predict(X)[0])

        # Map to risk score 0-100
        le = self._encs["label_encoder"]
        labels = le.classes_   # e.g. ['critical', 'safe', 'warning']
        crit_idx = list(labels).index("critical") if "critical" in labels else 2
        warn_idx = list(labels).index("warning")  if "warning"  in labels else 1
        xgb_score = (proba[crit_idx] * 1.0 + proba[warn_idx] * 0.5) * 100

        drift_score = self._lstm_drift_score(ppm_history)
        # Fuse: 70% XGBoost + 30% LSTM drift
        fused_score = round(0.70 * xgb_score + 0.30 * drift_score * 100, 1)
        fused_score = min(100, fused_score)

        status = "safe"
        if fused_score >= 65: status = "critical"
        elif fused_score >= 35: status = "warning"

        factors = self._contributing_factors(telemetry, registry, proba, drift_score)

        import json, pathlib
        fi_path = BASE / "models" / "feature_importance.json"
        feature_importance = {}
        if fi_path.exists():
            with open(fi_path) as f:
                feature_importance = json.load(f)

        return {
            "zone_id":           zone_id,
            "risk_score":        fused_score,
            "status":            status,
            "xgb_score":         round(float(xgb_score), 1),
            "drift_score":       round(drift_score * 100, 1),
            "contributing_factors": factors,
            "feature_importance":   feature_importance,
            "timestamp":         time.time(),
        }

    def run(self, zone_id: str, telemetry: dict, registry: dict, ppm_history: List[float]) -> dict:
        """Run correlation assessment and log risk score."""
        from agents.log_bus import log
        result = self.assess(zone_id, telemetry, registry, ppm_history)
        log(f"Correlation agent risk score: {result['risk_score']:.1f}% ({result['status']})")
        return result
