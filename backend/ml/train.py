"""
Train Random Forest, XGBoost, and ANN fraud-detection models.
Persists trained models and a metrics report for the dashboard.
"""
import os
import json
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    classification_report, confusion_matrix, roc_auc_score,
    precision_score, recall_score, f1_score, accuracy_score,
)
from xgboost import XGBClassifier
import joblib

from sklearn.neural_network import MLPClassifier
from data_generator import generate_transactions
from preprocess import build_preprocessor, transform, save_preprocessor

# Anchor paths to backend/ no matter where the script is invoked from.
_BACKEND_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(_BACKEND_ROOT, "models")
DATA_DIR = os.path.join(_BACKEND_ROOT, "data")
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)


def get_or_make_dataset() -> pd.DataFrame:
    path = os.path.join(DATA_DIR, "transactions.csv")
    if os.path.exists(path):
        return pd.read_csv(path)
    df = generate_transactions()
    df.to_csv(path, index=False)
    return df


def evaluate(y_true, y_pred, y_proba) -> dict:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, y_proba)),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
    }


def build_ann() -> MLPClassifier:
    """Multi-layer perceptron (Artificial Neural Network) using scikit-learn.
    Uses Adam optimizer + ReLU activations + early stopping on validation AUC."""
    return MLPClassifier(
        hidden_layer_sizes=(128, 64, 32),
        activation="relu",
        solver="adam",
        learning_rate_init=1e-3,
        batch_size=512,
        max_iter=40,
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=5,
        random_state=42,
        verbose=True,
    )


def main():
    print(">> Loading / generating dataset")
    df = get_or_make_dataset()
    print(f"   rows={len(df):,}  fraud_rate={df['is_fraud'].mean():.3%}")

    print(">> Building preprocessor")
    encoders, scaler, feature_cols = build_preprocessor(df)
    save_preprocessor(encoders, scaler, feature_cols, MODELS_DIR)

    X = transform(df, encoders, scaler, feature_cols)
    y = df["is_fraud"].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    metrics = {}

    # ---- Random Forest ----
    print(">> Training Random Forest")
    rf = RandomForestClassifier(
        n_estimators=200, max_depth=18, n_jobs=-1,
        class_weight="balanced", random_state=42,
    )
    rf.fit(X_train, y_train)
    rf_proba = rf.predict_proba(X_test)[:, 1]
    rf_pred = (rf_proba >= 0.5).astype(int)
    metrics["random_forest"] = evaluate(y_test, rf_pred, rf_proba)
    metrics["random_forest"]["feature_importances"] = dict(
        zip(feature_cols, rf.feature_importances_.tolist())
    )
    joblib.dump(rf, os.path.join(MODELS_DIR, "random_forest.joblib"))

    # ---- XGBoost ----
    print(">> Training XGBoost")
    pos_weight = (y_train == 0).sum() / max((y_train == 1).sum(), 1)
    xgb = XGBClassifier(
        n_estimators=400, max_depth=8, learning_rate=0.08,
        subsample=0.9, colsample_bytree=0.9,
        scale_pos_weight=pos_weight, eval_metric="auc",
        tree_method="hist", random_state=42, n_jobs=-1,
    )
    xgb.fit(X_train, y_train)
    xgb_proba = xgb.predict_proba(X_test)[:, 1]
    xgb_pred = (xgb_proba >= 0.5).astype(int)
    metrics["xgboost"] = evaluate(y_test, xgb_pred, xgb_proba)
    joblib.dump(xgb, os.path.join(MODELS_DIR, "xgboost.joblib"))

    # ---- ANN (MLP) ----
    print(">> Training ANN (MLP)")
    # Address class imbalance by oversampling positives.
    pos_idx = np.where(y_train == 1)[0]
    neg_idx = np.where(y_train == 0)[0]
    rng = np.random.default_rng(42)
    oversampled_pos = rng.choice(pos_idx, size=len(neg_idx), replace=True)
    balanced_idx = np.concatenate([neg_idx, oversampled_pos])
    rng.shuffle(balanced_idx)
    X_bal, y_bal = X_train[balanced_idx], y_train[balanced_idx]

    ann = build_ann()
    ann.fit(X_bal, y_bal)
    ann_proba = ann.predict_proba(X_test)[:, 1]
    ann_pred = (ann_proba >= 0.5).astype(int)
    metrics["ann"] = evaluate(y_test, ann_pred, ann_proba)
    joblib.dump(ann, os.path.join(MODELS_DIR, "ann.joblib"))

    # ---- Save metrics report ----
    with open(os.path.join(MODELS_DIR, "metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)

    print("\n=== Model performance summary ===")
    for name, m in metrics.items():
        print(f"{name:>14s}  acc={m['accuracy']:.4f}  prec={m['precision']:.4f}  "
              f"rec={m['recall']:.4f}  f1={m['f1']:.4f}  auc={m['roc_auc']:.4f}")


if __name__ == "__main__":
    main()
