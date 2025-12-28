import hmac
import hashlib
import time
import uuid
from datetime import datetime

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field, constr

from config import validate_config, WEBHOOK_SECRET
from models import init_db, get_conn
from storage import insert_message, list_messages, stats
from logging_utils import log_request
import metrics

# 🔴 THIS LINE MUST EXIST AT TOP LEVEL
app = FastAPI()


@app.on_event("startup")
def startup():
    validate_config()
    init_db()


@app.middleware("http")
async def middleware(request: Request, call_next):
    start = time.time()
    request.state.request_id = str(uuid.uuid4())
    response = await call_next(request)
    metrics.inc_http(request.url.path, response.status_code)
    log_request(request, response, start)
    return response


from typing_extensions import Annotated
from pydantic import BaseModel, Field, StringConstraints


PhoneStr = Annotated[
    str,
    StringConstraints(pattern=r"^\+\d+$")
]


class WebhookMsg(BaseModel):
    message_id: str = Field(..., min_length=1)
    from_: PhoneStr = Field(..., alias="from")
    to: PhoneStr
    ts: str = Field(..., pattern=r".*Z$")
    text: str | None = Field(None, max_length=4096)


@app.post("/webhook")
async def webhook(request: Request):
    body = await request.body()
    sig = request.headers.get("X-Signature")

    expected = hmac.new(
        WEBHOOK_SECRET.encode(), body, hashlib.sha256
    ).hexdigest()

    if not sig or not hmac.compare_digest(sig, expected):
        metrics.inc_webhook("invalid_signature")
        raise HTTPException(status_code=401, detail="invalid signature")

    payload = WebhookMsg.model_validate_json(body)

    result = insert_message({
        "message_id": payload.message_id,
        "from": payload.from_,
        "to": payload.to,
        "ts": payload.ts,
        "text": payload.text,
    })

    metrics.inc_webhook(result)
    return {"status": "ok"}


@app.get("/messages")
def messages(
    limit: int = 50,
    offset: int = 0,
    from_: str | None = None,
    since: str | None = None,
    q: str | None = None,
):
    rows, total = list_messages(
        {"from": from_, "since": since, "q": q},
        min(limit, 100),
        offset,
    )

    return {
        "data": [dict(r) for r in rows],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@app.get("/stats")
def get_stats():
    return stats()


@app.get("/health/live")
def live():
    return {"status": "ok"}


@app.get("/health/ready")
def ready():
    try:
        conn = get_conn()
        conn.execute("SELECT 1")
        conn.close()
        if not WEBHOOK_SECRET:
            raise Exception()
        return {"status": "ready"}
    except Exception:
        return JSONResponse(status_code=503, content={"status": "not ready"})


@app.get("/metrics")
def metrics_endpoint():
    return PlainTextResponse(metrics.render_metrics())
