"""
Synthetic transaction data generator for fraud detection training.
Simulates realistic banking/UPI/fintech transaction patterns.
"""
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import random

np.random.seed(42)
random.seed(42)

MERCHANT_CATEGORIES = [
    "grocery", "restaurant", "gas_station", "online_shopping",
    "electronics", "atm_withdrawal", "utility", "entertainment",
    "travel", "healthcare", "education", "p2p_transfer",
]

DEVICE_TYPES = ["mobile_android", "mobile_ios", "web_desktop", "web_mobile", "atm", "pos_terminal"]
PAYMENT_METHODS = ["upi", "card_credit", "card_debit", "net_banking", "wallet"]
COUNTRIES = ["IN", "US", "GB", "AE", "SG", "NG", "RU", "CN", "BR"]


def generate_transactions(n_legit: int = 95000, n_fraud: int = 5000) -> pd.DataFrame:
    """Generate a synthetic transaction dataset with ~5% fraud rate."""
    rows = []
    base_time = datetime.now() - timedelta(days=180)

    # ---- Legitimate transactions ----
    for i in range(n_legit):
        user_id = np.random.randint(1, 5001)
        amount = np.random.lognormal(mean=4.5, sigma=1.0)  # mostly small to mid amounts
        hour = int(np.random.normal(14, 4)) % 24
        ts = base_time + timedelta(days=np.random.randint(0, 180), hours=hour)

        rows.append({
            "transaction_id": f"TX{i:08d}",
            "user_id": user_id,
            "amount": round(amount, 2),
            "merchant_category": random.choice(MERCHANT_CATEGORIES),
            "payment_method": random.choices(PAYMENT_METHODS, weights=[0.5, 0.2, 0.15, 0.1, 0.05])[0],
            "device_type": random.choice(DEVICE_TYPES),
            "country": random.choices(COUNTRIES, weights=[0.85, 0.05, 0.02, 0.02, 0.02, 0.01, 0.01, 0.01, 0.01])[0],
            "hour": hour,
            "day_of_week": ts.weekday(),
            "is_weekend": int(ts.weekday() >= 5),
            "transaction_count_1h": np.random.poisson(1.2),
            "transaction_count_24h": np.random.poisson(8),
            "avg_amount_30d": round(np.random.lognormal(4.3, 0.8), 2),
            "amount_to_avg_ratio": round(amount / max(np.random.lognormal(4.3, 0.8), 1), 2),
            "distance_from_home_km": np.random.exponential(15),
            "time_since_last_tx_min": np.random.exponential(180),
            "new_device": int(np.random.random() < 0.05),
            "new_merchant": int(np.random.random() < 0.15),
            "ip_risk_score": round(np.random.beta(2, 8), 3),
            "timestamp": ts.isoformat(),
            "is_fraud": 0,
        })

    # ---- Fraudulent transactions ----
    for i in range(n_fraud):
        user_id = np.random.randint(1, 5001)
        # fraud tends to have unusual amounts (very high or oddly precise)
        if np.random.random() < 0.6:
            amount = np.random.lognormal(mean=7.5, sigma=1.2)  # large
        else:
            amount = np.random.lognormal(mean=3.0, sigma=0.4)  # testing small amounts
        hour = random.choices(range(24), weights=[3, 4, 5, 5, 4, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 3, 3, 3])[0]
        ts = base_time + timedelta(days=np.random.randint(0, 180), hours=hour)

        rows.append({
            "transaction_id": f"TX{n_legit + i:08d}",
            "user_id": user_id,
            "amount": round(amount, 2),
            "merchant_category": random.choices(MERCHANT_CATEGORIES, weights=[0.05, 0.05, 0.05, 0.25, 0.2, 0.15, 0.02, 0.05, 0.05, 0.02, 0.01, 0.1])[0],
            "payment_method": random.choices(PAYMENT_METHODS, weights=[0.2, 0.45, 0.2, 0.05, 0.1])[0],
            "device_type": random.choice(DEVICE_TYPES),
            "country": random.choices(COUNTRIES, weights=[0.3, 0.1, 0.05, 0.05, 0.05, 0.15, 0.15, 0.1, 0.05])[0],
            "hour": hour,
            "day_of_week": ts.weekday(),
            "is_weekend": int(ts.weekday() >= 5),
            "transaction_count_1h": np.random.poisson(5),  # bursty
            "transaction_count_24h": np.random.poisson(20),
            "avg_amount_30d": round(np.random.lognormal(4.3, 0.8), 2),
            "amount_to_avg_ratio": round(np.random.uniform(3, 25), 2),  # way above avg
            "distance_from_home_km": np.random.exponential(800),  # far away
            "time_since_last_tx_min": np.random.exponential(15),  # very recent
            "new_device": int(np.random.random() < 0.45),
            "new_merchant": int(np.random.random() < 0.7),
            "ip_risk_score": round(np.random.beta(6, 3), 3),
            "timestamp": ts.isoformat(),
            "is_fraud": 1,
        })

    df = pd.DataFrame(rows).sample(frac=1, random_state=42).reset_index(drop=True)
    return df


if __name__ == "__main__":
    import os
    os.makedirs("data", exist_ok=True)
    df = generate_transactions()
    df.to_csv("data/transactions.csv", index=False)
    print(f"Generated {len(df)} transactions ({df['is_fraud'].sum()} fraud) -> data/transactions.csv")
