import json
import logging
import os
import random
import time
from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

SERVICE_NAME = os.getenv("SERVICE_NAME", "api-service")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

logger = logging.getLogger(SERVICE_NAME)
logger.setLevel(LOG_LEVEL)
handler = logging.StreamHandler()
handler.setFormatter(logging.Formatter("%(message)s"))
logger.addHandler(handler)

app = FastAPI(title="Cloud Incident Anomaly Research API")


class LoginRequest(BaseModel):
    username: str
    password: str


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def emit_log(
    *,
    endpoint: str,
    method: str,
    status_code: int,
    duration_ms: float,
    user_id: Optional[str] = None,
    scenario: str = "normal",
    error_type: Optional[str] = None,
    auth_success: Optional[bool] = None,
) -> None:
    event = {
        "timestamp": now_iso(),
        "service": SERVICE_NAME,
        "endpoint": endpoint,
        "method": method,
        "status_code": status_code,
        "duration_ms": round(duration_ms, 2),
        "user_id": user_id,
        "scenario": scenario,
        "error_type": error_type,
        "auth_success": auth_success,
    }
    logger.info(json.dumps(event, separators=(",", ":")))


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = None
    error_type = None
    try:
        response = await call_next(request)
        return response
    except Exception as exc:
        error_type = exc.__class__.__name__
        raise
    finally:
        duration_ms = (time.perf_counter() - start) * 1000
        status_code = response.status_code if response else 500
        emit_log(
            endpoint=request.url.path,
            method=request.method,
            status_code=status_code,
            duration_ms=duration_ms,
            scenario=request.headers.get("x-scenario", "normal"),
            error_type=error_type,
        )


@app.get("/health")
def health():
    return {"status": "ok", "service": SERVICE_NAME}


@app.get("/api/search")
def search(q: str = ""):
    if random.random() < 0.02:
        raise HTTPException(status_code=500, detail="search dependency failure")
    time.sleep(random.uniform(0.01, 0.06))
    return {"query": q, "results": ["doc-1", "doc-2", "doc-3"]}


@app.post("/api/login")
def login(payload: LoginRequest, request: Request):
    scenario = request.headers.get("x-scenario", "normal")
    start = time.perf_counter()

    if scenario == "latency_spike":
        time.sleep(random.uniform(0.4, 1.2))
    else:
        time.sleep(random.uniform(0.02, 0.08))

    success = payload.password == "correct-horse"
    status_code = 200 if success else 401
    duration_ms = (time.perf_counter() - start) * 1000
    emit_log(
        endpoint="/api/login",
        method="POST",
        status_code=status_code,
        duration_ms=duration_ms,
        user_id=payload.username,
        scenario=scenario,
        auth_success=success,
        error_type=None if success else "InvalidCredentials",
    )

    if not success:
        raise HTTPException(status_code=401, detail="invalid credentials")
    return {"status": "authenticated", "user": payload.username}


@app.get("/api/orders/{order_id}")
def get_order(order_id: int, request: Request):
    scenario = request.headers.get("x-scenario", "normal")
    if scenario == "error_spike" and random.random() < 0.45:
        raise HTTPException(status_code=500, detail="database timeout")
    time.sleep(random.uniform(0.03, 0.09))
    return {"order_id": order_id, "status": "processing"}


@app.post("/api/checkout")
def checkout(request: Request):
    scenario = request.headers.get("x-scenario", "normal")
    if scenario == "latency_spike":
        time.sleep(random.uniform(0.5, 1.5))
    elif scenario == "error_spike" and random.random() < 0.35:
        raise HTTPException(status_code=503, detail="payment provider unavailable")
    else:
        time.sleep(random.uniform(0.08, 0.18))
    return {"status": "accepted"}
