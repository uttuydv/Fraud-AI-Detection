"""Feature engineering and preprocessing pipeline."""
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, LabelEncoder
import joblib
import os

NUMERIC_FEATURES = [
    "amount", "hour", "day_of_week", "is_weekend",
    "transaction_count_1h", "transaction_count_24h",
    "avg_amount_30d", "amount_to_avg_ratio",
    "distance_from_home_km", "time_since_last_tx_min",
    "new_device", "new_merchant", "ip_risk_score",
]
CATEGORICAL_FEATURES = ["merchant_category", "payment_method", "device_type", "country"]


def build_preprocessor(df: pd.DataFrame):
    """Fit encoders and scaler on the dataset and return them."""
    encoders = {}
    for col in CATEGORICAL_FEATURES:
        le = LabelEncoder()
        le.fit(df[col].astype(str))
        encoders[col] = le

    df_encoded = encode(df, encoders)
    feature_cols = NUMERIC_FEATURES + CATEGORICAL_FEATURES
    scaler = StandardScaler()
    scaler.fit(df_encoded[feature_cols])
    return encoders, scaler, feature_cols


def encode(df: pd.DataFrame, encoders: dict) -> pd.DataFrame:
    df = df.copy()
    for col, le in encoders.items():
        # handle unseen labels
        df[col] = df[col].astype(str).map(
            lambda v: le.transform([v])[0] if v in le.classes_ else -1
        )
    return df


def transform(df: pd.DataFrame, encoders: dict, scaler: StandardScaler, feature_cols: list) -> np.ndarray:
    df_enc = encode(df, encoders)
    X = df_enc[feature_cols].astype(float).values
    return scaler.transform(X)


def save_preprocessor(encoders, scaler, feature_cols, path: str = "models"):
    os.makedirs(path, exist_ok=True)
    joblib.dump({
        "encoders": encoders,
        "scaler": scaler,
        "feature_cols": feature_cols,
    }, os.path.join(path, "preprocessor.joblib"))


def load_preprocessor(path: str = "models"):
    bundle = joblib.load(os.path.join(path, "preprocessor.joblib"))
    return bundle["encoders"], bundle["scaler"], bundle["feature_cols"]
