"""Transactions, alerts, analytics, and live-simulation endpoints."""
import asyncio
import random
import uuid
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..ml_service import ModelService
from ..models import Transaction, Alert, User
from ..schemas import TransactionOut, AlertOut, StatsResponse
from ..security import get_current_user
from ..ws_manager import manager
from ml.data_generator import (  # type: ignore
    MERCHANT_CATEGORIES, DEVICE_TYPES, PAYMENT_METHODS, COUNTRIES,
)

router = APIRouter(prefix="/api", tags=["transactions"])


@router.get("/transactions", response_model=list[TransactionOut])
async def list_transactions(
    limit: int = Query(50, ge=1, le=500),
    offset: int = 0,
    risk_level: str | None = None,
    fraud_only: bool = False,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = select(Transaction).order_by(desc(Transaction.timestamp))
    if risk_level:
        q = q.where(Transaction.risk_level == risk_level.upper())
    if fraud_only:
        q = q.where(Transaction.is_fraud_predicted.is_(True))
    q = q.offset(offset).limit(limit)
    res = await db.execute(q)
    return res.scalars().all()


@router.get("/transactions/{transaction_id}", response_model=TransactionOut)
async def get_transaction(
    transaction_id: str,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    res = await db.execute(select(Transaction).where(Transaction.transaction_id == transaction_id))
    tx = res.scalar_one_or_none()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return tx


@router.get("/alerts", response_model=list[AlertOut])
async def list_alerts(
    limit: int = 50,
    unacknowledged: bool = False,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = select(Alert).order_by(desc(Alert.created_at)).limit(limit)
    if unacknowledged:
        q = q.where(Alert.acknowledged.is_(False))
    res = await db.execute(q)
    return res.scalars().all()


@router.post("/alerts/{alert_id}/acknowledge", response_model=AlertOut)
async def ack_alert(
    alert_id: int,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    res = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = res.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.acknowledged = True
    await db.commit()
    await db.refresh(alert)
    return alert


@router.get("/stats", response_model=StatsResponse)
async def stats(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    total = (await db.execute(select(func.count(Transaction.id)))).scalar_one()
    fraud = (await db.execute(
        select(func.count(Transaction.id)).where(Transaction.is_fraud_predicted.is_(True))
    )).scalar_one()
    alerts_total = (await db.execute(select(func.count(Alert.id)))).scalar_one()
    alerts_un = (await db.execute(
        select(func.count(Alert.id)).where(Alert.acknowledged.is_(False))
    )).scalar_one()
    avg_risk = (await db.execute(select(func.avg(Transaction.risk_score)))).scalar_one() or 0.0

    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    tx_today = (await db.execute(
        select(func.count(Transaction.id)).where(Transaction.timestamp >= today)
    )).scalar_one()
    fraud_today = (await db.execute(
        select(func.count(Transaction.id))
        .where(Transaction.timestamp >= today)
        .where(Transaction.is_fraud_predicted.is_(True))
    )).scalar_one()

    return StatsResponse(
        total_transactions=total,
        total_fraud=fraud,
        fraud_rate=round((fraud / total) if total else 0.0, 4),
        total_alerts=alerts_total,
        unacknowledged_alerts=alerts_un,
        avg_risk_score=round(float(avg_risk), 2),
        transactions_today=tx_today,
        fraud_today=fraud_today,
    )


@router.get("/analytics/trends")
async def trends(
    days: int = Query(14, ge=1, le=90),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    since = datetime.utcnow() - timedelta(days=days)
    res = await db.execute(
        select(Transaction.timestamp, Transaction.is_fraud_predicted, Transaction.amount,
               Transaction.risk_level, Transaction.merchant_category, Transaction.country)
        .where(Transaction.timestamp >= since)
    )
    rows = res.all()

    by_day: dict[str, dict] = {}
    by_category: dict[str, int] = {}
    by_country: dict[str, int] = {}
    by_risk: dict[str, int] = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
    for ts, is_fraud, amount, level, cat, country in rows:
        day = ts.strftime("%Y-%m-%d")
        d = by_day.setdefault(day, {"date": day, "total": 0, "fraud": 0, "amount": 0.0})
        d["total"] += 1
        d["amount"] += float(amount)
        if is_fraud:
            d["fraud"] += 1
            by_category[cat] = by_category.get(cat, 0) + 1
            by_country[country] = by_country.get(country, 0) + 1
        by_risk[level] = by_risk.get(level, 0) + 1

    return {
        "by_day": sorted(by_day.values(), key=lambda x: x["date"]),
        "by_category": [{"category": k, "fraud_count": v} for k, v in sorted(by_category.items(), key=lambda x: -x[1])],
        "by_country": [{"country": k, "fraud_count": v} for k, v in sorted(by_country.items(), key=lambda x: -x[1])],
        "by_risk_level": by_risk,
    }


@router.post("/simulate/{count}")
async def simulate(
    count: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Generate `count` random transactions, score them, store, and broadcast."""
    if count < 1 or count > 100:
        raise HTTPException(400, "count must be between 1 and 100")
    svc = ModelService.instance()
    if not svc.loaded:
        raise HTTPException(503, "ML models not loaded")

    created = []
    for _i in range(count):
        is_likely_fraud = random.random() < 0.15
        tx = _random_tx(is_likely_fraud)
        res = svc.predict(tx, model_name="xgboost")
        now = datetime.utcnow()
        tx_id = f"TX-{uuid.uuid4().hex[:12].upper()}"
        row = Transaction(
            transaction_id=tx_id, owner_id=user.id,
            amount=tx["amount"], merchant_category=tx["merchant_category"],
            payment_method=tx["payment_method"], device_type=tx["device_type"],
            country=tx["country"],
            fraud_probability=res["fraud_probability"], risk_score=res["risk_score"],
            risk_level=res["risk_level"], is_fraud_predicted=res["is_fraud_predicted"],
            model_used=res["model_used"], explanation=res["explanation"],
            timestamp=now, features_json="{}",
        )
        db.add(row)
        if res["risk_level"] in ("HIGH", "CRITICAL"):
            db.add(Alert(transaction_id=tx_id, severity=res["risk_level"], message=res["explanation"]))
        created.append(tx_id)
        await manager.broadcast({
            "type": "transaction",
            "data": {
                "transaction_id": tx_id, "amount": tx["amount"],
                "merchant_category": tx["merchant_category"], "country": tx["country"],
                "fraud_probability": res["fraud_probability"], "risk_score": res["risk_score"],
                "risk_level": res["risk_level"], "is_fraud_predicted": res["is_fraud_predicted"],
                "model_used": res["model_used"], "timestamp": now.isoformat(),
            },
        })
        await asyncio.sleep(0.05)

    await db.commit()
    return {"created": len(created), "transaction_ids": created}


def _random_tx(is_fraud: bool) -> dict:
    if is_fraud:
        return {
            "amount": round(random.uniform(2000, 80000), 2),
            "merchant_category": random.choice(["online_shopping", "electronics", "atm_withdrawal", "p2p_transfer"]),
            "payment_method": random.choice(["card_credit", "upi"]),
            "device_type": random.choice(DEVICE_TYPES),
            "country": random.choice(["RU", "NG", "CN", "IN"]),
            "hour": random.choice([0, 1, 2, 3, 22, 23]),
            "day_of_week": random.randint(0, 6),
            "is_weekend": random.randint(0, 1),
            "transaction_count_1h": random.randint(4, 12),
            "transaction_count_24h": random.randint(15, 30),
            "avg_amount_30d": round(random.uniform(100, 800), 2),
            "amount_to_avg_ratio": round(random.uniform(5, 20), 2),
            "distance_from_home_km": round(random.uniform(500, 5000), 2),
            "time_since_last_tx_min": round(random.uniform(0.5, 8), 2),
            "new_device": 1,
            "new_merchant": 1,
            "ip_risk_score": round(random.uniform(0.6, 0.95), 2),
        }
    return {
        "amount": round(random.lognormvariate(4.5, 1.0), 2),
        "merchant_category": random.choice(MERCHANT_CATEGORIES),
        "payment_method": random.choice(PAYMENT_METHODS),
        "device_type": random.choice(DEVICE_TYPES),
        "country": random.choices(COUNTRIES, weights=[0.85, 0.05, 0.02, 0.02, 0.02, 0.01, 0.01, 0.01, 0.01])[0],
        "hour": random.randint(8, 22),
        "day_of_week": random.randint(0, 6),
        "is_weekend": random.randint(0, 1),
        "transaction_count_1h": random.randint(0, 3),
        "transaction_count_24h": random.randint(2, 12),
        "avg_amount_30d": round(random.uniform(100, 1000), 2),
        "amount_to_avg_ratio": round(random.uniform(0.3, 2.0), 2),
        "distance_from_home_km": round(random.uniform(0, 30), 2),
        "time_since_last_tx_min": round(random.uniform(30, 600), 2),
        "new_device": 0,
        "new_merchant": int(random.random() < 0.2),
        "ip_risk_score": round(random.uniform(0.0, 0.3), 2),
    }
