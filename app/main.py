import asyncio
import logging
import random
import threading
import time
import uuid

import psutil
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

app = FastAPI(title="Production-like Monitoring Demo")

# ==========================================================
# Logging
# ==========================================================
import sys

logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s "
        "level=%(levelname)s "
        "request_id=%(request_id)s "
        "method=%(method)s "
        "path=%(path)s "
        "status=%(status)s "
        "message=%(message)s"
    ),
    stream=sys.stdout,
)

logger = logging.getLogger(__name__)

# ==========================================================
# Metrics
# ==========================================================

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "Request latency",
    ["method", "endpoint"],
)

IN_PROGRESS_REQUESTS = Gauge(
    "http_requests_in_progress",
    "Current in-flight requests",
)

CPU_USAGE = Gauge(
    "system_cpu_usage_percent",
    "CPU usage percentage",
)

MEMORY_USAGE = Gauge(
    "system_memory_usage_percent",
    "Memory usage percentage",
)

REQUEST_SIZE = Histogram(
    "http_request_size_bytes",
    "Request payload size",
)

RESPONSE_SIZE = Histogram(
    "http_response_size_bytes",
    "Response payload size",
)

ERROR_COUNT = Counter(
    "http_errors_total",
    "Total failed requests",
    ["endpoint", "status"],
)

# ==========================================================
# Fake DB
# ==========================================================

fake_users = {
    1: {"id": 1, "name": "Alice"},
    2: {"id": 2, "name": "Bob"},
}


# ==========================================================
# Background system metrics collector
# ==========================================================

def collect_system_metrics():
    while True:
        CPU_USAGE.set(psutil.cpu_percent(interval=1))
        MEMORY_USAGE.set(psutil.virtual_memory().percent)
        time.sleep(2)


@app.on_event("startup")
def startup():
    thread = threading.Thread(
        target=collect_system_metrics,
        daemon=True,
    )
    thread.start()


# ==========================================================
# Middleware
# ==========================================================

@app.middleware("http")
async def metrics_middleware(request: Request, call_next):

    request_id = str(uuid.uuid4())

    start = time.time()
    endpoint = request.url.path
    method = request.method

    IN_PROGRESS_REQUESTS.inc()

    try:
        body = await request.body()
        REQUEST_SIZE.observe(len(body))

        response = await call_next(request)

        duration = time.time() - start

        REQUEST_COUNT.labels(
            method=method,
            endpoint=endpoint,
            status=response.status_code,
        ).inc()

        REQUEST_DURATION.labels(
            method=method,
            endpoint=endpoint,
        ).observe(duration)

        content_length = response.headers.get(
            "content-length", 0
        )

        RESPONSE_SIZE.observe(int(content_length))

        if response.status_code >= 400:
            ERROR_COUNT.labels(
                endpoint=endpoint,
                status=response.status_code,
            ).inc()

        logger.info(
            "request_completed",
            extra={
                "request_id": request_id,
                "method": method,
                "path": endpoint,
                "status": response.status_code,
            },
        )

        return response
    except Exception as e:
        logger.exception(
            "request_failed",
            extra={
                "request_id": request_id,
                "method": method,
                "path": endpoint,
                "status": 500,
            },
        )
        raise
    finally:
        IN_PROGRESS_REQUESTS.dec()


# ==========================================================
# API Endpoints
# ==========================================================

@app.get("/")
async def home():
    return {"service": "fastapi-monitoring-demo"}


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/users")
async def get_users():

    # simulate DB latency
    await asyncio.sleep(random.uniform(0.05, 0.4))

    return list(fake_users.values())


@app.get("/users/{user_id}")
async def get_user(user_id: int):

    await asyncio.sleep(random.uniform(0.1, 0.8))

    user = fake_users.get(user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    return user


@app.post("/users")
async def create_user(payload: dict):

    await asyncio.sleep(random.uniform(0.2, 1.0))

    user_id = max(fake_users.keys()) + 1

    user = {
        "id": user_id,
        "name": payload.get("name"),
    }

    fake_users[user_id] = user

    return user


@app.get("/slow")
async def slow_endpoint():

    # intentionally slow endpoint
    await asyncio.sleep(random.uniform(2, 5))

    return {"message": "slow response"}


@app.get("/cpu-intensive")
async def cpu_intensive():

    total = 0
    for i in range(10_000_000):
        total += i * i

    return {"result": total}


@app.get("/random-error")
async def random_error():

    await asyncio.sleep(0.2)

    if random.random() < 0.35:
        raise HTTPException(
            status_code=500,
            detail="simulated internal failure",
        )

    return {"status": "success"}


# ==========================================================
# Prometheus metrics
# ==========================================================

@app.get("/metrics")
def metrics():
    return Response(
        generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )