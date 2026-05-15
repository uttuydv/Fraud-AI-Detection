"""Real-time fraud-prediction endpoints."""
import json
import uuid
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..ml_service import ModelService
from ..models import Transaction, Alert, User
from ..schemas import TransactionInput, PredictionResponse
from ..security import get_current_user
from ..ws_manager import manager

router = APIRouter(prefix="/api/predict", tags=["predictions"])


def _tx_to_dict(payload: TransactionInput) -> dict:
    d = payload.model_dump()
    d.pop("model", None)
    d.pop("transaction_id", None)
    return d


@router.post("", response_model=PredictionResponse)
async def predict(
    payload: TransactionInput,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    svc = ModelService.instance()
    if not svc.loaded:
        raise HTTPException(status_code=503, detail="ML models not loaded. Run training first.")

    tx_id = payload.transaction_id or f"TX-{uuid.uuid4().hex[:12].upper()}"
    result = svc.predict(_tx_to_dict(payload), payload.model)
    now = datetime.utcnow()

    tx = Transaction(
        transaction_id=tx_id,
        owner_id=user.id,
        amount=payload.amount,
        merchant_category=payload.merchant_category,
        payment_method=payload.payment_method,
        device_type=payload.device_type,
        country=payload.country,
        fraud_probability=result["fraud_probability"],
        risk_score=result["risk_score"],
        risk_level=result["risk_level"],
        is_fraud_predicted=result["is_fraud_predicted"],
        model_used=result["model_used"],
        explanation=result["explanation"],
        timestamp=now,
        features_json=json.dumps(_tx_to_dict(payload)),
    )
    db.add(tx)

    if result["risk_level"] in ("HIGH", "CRITICAL"):
        alert = Alert(
            transaction_id=tx_id,
            severity=result["risk_level"],
            message=result["explanation"],
        )
        db.add(alert)

    await db.commit()

    response = PredictionResponse(
        transaction_id=tx_id,
        fraud_probability=result["fraud_probability"],
        risk_score=result["risk_score"],
        risk_level=result["risk_level"],
        is_fraud_predicted=result["is_fraud_predicted"],
        model_used=result["model_used"],
        explanation=result["explanation"],
        top_risk_factors=result["top_risk_factors"],
        timestamp=now,
    )

    # Broadcast new transaction over WebSocket so dashboards update instantly.
    await manager.broadcast({
        "type": "transaction",
        "data": {
            "transaction_id": tx_id,
            "amount": payload.amount,
            "merchant_category": payload.merchant_category,
            "country": payload.country,
            "fraud_probability": result["fraud_probability"],
            "risk_score": result["risk_score"],
            "risk_level": result["risk_level"],
            "is_fraud_predicted": result["is_fraud_predicted"],
            "model_used": result["model_used"],
            "timestamp": now.isoformat(),
        },
    })
    return response


@router.get("/metrics")
async def model_metrics(_: User = Depends(get_current_user)):
    """Return saved performance metrics for the model comparison dashboard."""
    svc = ModelService.instance()
    return {"loaded": svc.loaded, "metrics": svc.metrics}
