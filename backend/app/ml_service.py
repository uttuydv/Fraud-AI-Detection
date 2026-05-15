"""
Model registry & inference service.
Loads all three models on startup and exposes a unified prediction interface
with explanations, risk scoring, and feature importance.
"""
from __future__ import annotations
import json
import os
import threading
from typing import Optional
import numpy as np
import pandas as pd
import joblib

from .config import settings


class ModelService:
    """Singleton holding the trained fraud-detection models in memory."""

    _instance: Optional["ModelService"] = None
    _lock = threading.Lock()

    def __init__(self):
        self.encoders = None
        self.scaler = None
        self.feature_cols: list[str] = []
        self.rf = None
        self.xgb = None
        self.ann = None
        self.metrics: dict = {}
        self.feature_importances: dict[str, float] = {}
        self.loaded = False

    @classmethod
    def instance(cls) -> "ModelService":
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls()
        return cls._instance

    # ------------------------------------------------------------------
    def load(self, models_dir: str = None):
        models_dir = models_dir or settings.models_dir
        pre_path = os.path.join(models_dir, "preprocessor.joblib")
        if not os.path.exists(pre_path):
            print(f"[ml] preprocessor missing in {models_dir!r} - run training first.")
            return
        bundle = joblib.load(pre_path)
        self.encoders = bundle["encoders"]
        self.scaler = bundle["scaler"]
        self.feature_cols = bundle["feature_cols"]

        rf_path = os.path.join(models_dir, "random_forest.joblib")
        xgb_path = os.path.join(models_dir, "xgboost.joblib")
        ann_path = os.path.join(models_dir, "ann.joblib")
        metrics_path = os.path.join(models_dir, "metrics.json")

        if os.path.exists(rf_path):
            self.rf = joblib.load(rf_path)
        if os.path.exists(xgb_path):
            self.xgb = joblib.load(xgb_path)
        if os.path.exists(ann_path):
            self.ann = joblib.load(ann_path)
        if os.path.exists(metrics_path):
            with open(metrics_path) as f:
                self.metrics = json.load(f)
            fi = self.metrics.get("random_forest", {}).get("feature_importances", {})
            self.feature_importances = fi

        self.loaded = True
        print(f"[ml] loaded models: RF={bool(self.rf)} XGB={bool(self.xgb)} ANN={bool(self.ann)}")

    # ------------------------------------------------------------------
    def _preprocess_one(self, tx: dict) -> np.ndarray:
        df = pd.DataFrame([tx])
        from ml.preprocess import transform  # type: ignore
        return transform(df, self.encoders, self.scaler, self.feature_cols)

    def predict(self, tx: dict, model_name: str = "xgboost") -> dict:
        if not self.loaded:
            raise RuntimeError("Models not loaded. Run training first.")

        X = self._preprocess_one(tx)

        model_name = (model_name or "xgboost").lower()
        if model_name == "random_forest" and self.rf is not None:
            proba = float(self.rf.predict_proba(X)[0, 1])
            used = "random_forest"
        elif model_name == "ann" and self.ann is not None:
            proba = float(self.ann.predict_proba(X)[0, 1])
            used = "ann"
        elif self.xgb is not None:
            proba = float(self.xgb.predict_proba(X)[0, 1])
            used = "xgboost"
        elif self.rf is not None:
            proba = float(self.rf.predict_proba(X)[0, 1])
            used = "random_forest"
        else:
            raise RuntimeError("No model available")

        risk_score = round(proba * 100, 2)
        if proba >= settings.risk_high:
            level = "CRITICAL"
        elif proba >= settings.risk_medium:
            level = "HIGH"
        elif proba >= settings.risk_low:
            level = "MEDIUM"
        else:
            level = "LOW"

        top_factors = self._top_risk_factors(tx)
        explanation = self._explain(tx, proba, top_factors)

        return {
            "fraud_probability": round(proba, 4),
            "risk_score": risk_score,
            "risk_level": level,
            "is_fraud_predicted": proba >= 0.5,
            "model_used": used,
            "top_risk_factors": top_factors,
            "explanation": explanation,
        }

    # ------------------------------------------------------------------
    def _top_risk_factors(self, tx: dict, k: int = 4) -> list[dict]:
        """Heuristic per-transaction risk factor ranking using RF importances + tx values."""
        rules = [
            ("amount_to_avg_ratio", tx.get("amount_to_avg_ratio", 1) > 3,
             "Transaction amount is far above the user's 30-day average"),
            ("distance_from_home_km", tx.get("distance_from_home_km", 0) > 500,
             "Transaction location is unusually far from home"),
            ("ip_risk_score", tx.get("ip_risk_score", 0) > 0.6,
             "Originating IP has a high risk reputation score"),
            ("new_device", tx.get("new_device", 0) == 1,
             "Transaction originated from a new/unrecognized device"),
            ("new_merchant", tx.get("new_merchant", 0) == 1,
             "First-time merchant for this user"),
            ("transaction_count_1h", tx.get("transaction_count_1h", 0) > 4,
             "High transaction velocity within the last hour"),
            ("time_since_last_tx_min", tx.get("time_since_last_tx_min", 999) < 5,
             "Multiple transactions in very short succession"),
            ("hour", tx.get("hour", 12) in (0, 1, 2, 3, 4),
             "Transaction made during unusual late-night hours"),
            ("country", tx.get("country", "IN") not in ("IN", "US", "GB"),
             "Transaction originated from a higher-risk country"),
        ]
        factors = []
        for feat, triggered, msg in rules:
            if triggered:
                imp = float(self.feature_importances.get(feat, 0.05))
                factors.append({"feature": feat, "weight": round(imp, 4), "reason": msg})
        factors.sort(key=lambda x: x["weight"], reverse=True)
        return factors[:k]

    def _explain(self, tx: dict, proba: float, factors: list[dict]) -> str:
        pct = f"{proba * 100:.1f}%"
        if not factors:
            if proba < 0.3:
                return (f"Transaction appears legitimate (fraud probability {pct}). "
                        f"All key behavioural signals are within normal bounds for this user.")
            return (f"Fraud probability is {pct}. No single strong red flag, but the combined "
                    f"feature pattern is mildly atypical. Manual review optional.")
        bullets = "; ".join(f["reason"] for f in factors)
        return (f"Fraud probability {pct}. Primary drivers: {bullets}.")
