import time
import uuid
from typing import Dict, Any, List

from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.responses import JSONResponse

EMAIL = "24f2007613@ds.study.iitm.ac.in"
API_KEY = "ak_33h2xi1eu8vtosuib0g6ehoi"

app = FastAPI()


@app.middleware("http")
async def add_observability_headers(request: Request, call_next):
    start = time.perf_counter()
    request_id = str(uuid.uuid4())

    response: Response = await call_next(request)

    process_time = time.perf_counter() - start
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time"] = f"{process_time:.6f}"
    return response


@app.options("/analytics")
async def analytics_preflight():
    response = Response(status_code=200)
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-API-Key"
    return response


@app.post("/analytics")
async def analytics(request: Request):
    key = request.headers.get("X-API-Key")
    if key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")

    data: Dict[str, Any] = await request.json()
    events: Any = data.get("events", [])
    if not isinstance(events, list):
        raise HTTPException(status_code=400, detail="Invalid events list")

    total_events: int = len(events)

    users: List[str] = [e.get("user") for e in events if "user" in e]
    unique_users: int = len(set(users))

    revenue: float = 0.0
    per_user_amounts: Dict[str, float] = {}

    for e in events:
        user = e.get("user")
        amount = e.get("amount", 0)

        try:
            amount = float(amount)
        except (TypeError, ValueError):
            continue

        if amount > 0:
            revenue += amount
            if user is not None:
                per_user_amounts[user] = per_user_amounts.get(user, 0.0) + amount

    top_user = None
    if per_user_amounts:
        top_user = max(per_user_amounts.items(), key=lambda kv: kv[1])[0]

    result = {
        "email": EMAIL,
        "total_events": total_events,
        "unique_users": unique_users,
        "revenue": round(revenue, 4),
        "top_user": top_user,
    }

    response = JSONResponse(content=result)
    response.headers["Access-Control-Allow-Origin"] = "*"
    return response