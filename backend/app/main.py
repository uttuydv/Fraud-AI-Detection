"""FastAPI application entry point."""
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import init_db
from .ml_service import ModelService
from .ws_manager import manager
from .routers import auth, predictions, transactions


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    ModelService.instance().load()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Production-ready AI fraud detection for banking, fintech, and UPI.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(predictions.router)
app.include_router(transactions.router)


@app.get("/")
async def root():
    return {
        "service": settings.app_name,
        "status": "ok",
        "models_loaded": ModelService.instance().loaded,
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.websocket("/ws/live")
async def ws_live(ws: WebSocket):
    """Live transaction feed - the dashboard subscribes here."""
    await manager.connect(ws)
    try:
        while True:
            # Keep connection alive; ignore client messages.
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(ws)
