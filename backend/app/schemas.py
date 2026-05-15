"""Pydantic request/response schemas."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---- Auth ----
class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class UserOut(BaseModel):
    id: int
    username: str
    email: EmailStr
    is_admin: bool

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class LoginRequest(BaseModel):
    username: str
    password: str


# ---- Transactions / Prediction ----
class TransactionInput(BaseModel):
    transaction_id: Optional[str] = None
    user_id: int = 1
    amount: float
    merchant_category: str
    payment_method: str
    device_type: str
    country: str = "IN"
    hour: int = Field(ge=0, le=23)
    day_of_week: int = Field(ge=0, le=6)
    is_weekend: int = 0
    transaction_count_1h: int = 1
    transaction_count_24h: int = 5
    avg_amount_30d: float = 500.0
    amount_to_avg_ratio: float = 1.0
    distance_from_home_km: float = 5.0
    time_since_last_tx_min: float = 60.0
    new_device: int = 0
    new_merchant: int = 0
    ip_risk_score: float = 0.1
    model: str = "xgboost"  # xgboost | random_forest | ann


class PredictionResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    transaction_id: str
    fraud_probability: float
    risk_score: float
    risk_level: str  # LOW | MEDIUM | HIGH | CRITICAL
    is_fraud_predicted: bool
    model_used: str
    explanation: str
    top_risk_factors: list[dict]
    timestamp: datetime


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())
    id: int
    transaction_id: str
    amount: float
    merchant_category: str
    payment_method: str
    device_type: str
    country: str
    fraud_probability: float
    risk_score: float
    risk_level: str
    is_fraud_predicted: bool
    model_used: str
    timestamp: datetime


class AlertOut(BaseModel):
    id: int
    transaction_id: str
    severity: str
    message: str
    acknowledged: bool
    created_at: datetime

    class Config:
        from_attributes = True


class StatsResponse(BaseModel):
    total_transactions: int
    total_fraud: int
    fraud_rate: float
    total_alerts: int
    unacknowledged_alerts: int
    avg_risk_score: float
    transactions_today: int
    fraud_today: int
