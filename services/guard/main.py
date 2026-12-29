import secrets
import time
from contextlib import asynccontextmanager
from uuid import UUID, uuid4

from common.db import connect
from common.devices import device_key
from common.signing import Intent, device_message, verify
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from guard import reviews
from guard.history import score_intent
from guard.pins import check_pin, seed_pins
from guard.risk import ALLOW_UP_TO, VERIFY_UP_TO
from guard.settlement import approve, settle
from guard.store import Decision, lock_intent, record
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

INTENT_LIFETIME_SECONDS = 120


@asynccontextmanager
async def lifespan(app):
    seed_pins()
    yield


app = FastAPI(title="guard", lifespan=lifespan)
app.include_router(reviews.router)


class IntentRequest(BaseModel):
    from_account: str
    to_account: str
    amount_paise: int = Field(strict=True, gt=0, le=10**12)
    device_id: UUID


class Authorization(BaseModel):
    intent: Intent
    signature: str = Field(max_length=200)
    pin: str | None = Field(default=None, pattern=r"^\d{6}$")


@app.get("/health")
def health():
    return {"service": "guard", "status": "ok"}


@app.post("/intents", status_code=201)
def create_intent(request: IntentRequest):
    intent = Intent(
        payment_id=uuid4(),
        currency="INR",
        nonce=secrets.token_hex(16),
        expires_at=int(time.time()) + INTENT_LIFETIME_SECONDS,
        **request.model_dump(),
    )
    payload = intent.model_dump(mode="json")
    with connect() as db:
        if device_key(db, intent.device_id, intent.from_account) is None:
            raise HTTPException(422, "unknown device")
        db.execute(
            "INSERT INTO guard.intents (id, payload, nonce, expires_at, status) "
            "VALUES (%s, %s, %s, to_timestamp(%s), 'pending')",
            (intent.payment_id, Jsonb(payload), intent.nonce, intent.expires_at),
        )
    return payload


@app.post("/authorizations")
def authorize(authorization: Authorization):
    intent = authorization.intent
    with connect() as db:
        stored = lock_intent(db, intent.payment_id)
        if stored is None:
            raise HTTPException(404, "payment not found")
        if stored["status"] not in ("pending", "pin_required", "approved"):
            raise HTTPException(409, f"payment already {stored['status']}")
        decision = decide(db, authorization, stored)
        record(db, intent.payment_id, decision, authorization.signature)
    if decision.status == "blocked" or (
        decision.status == "pin_required" and decision.reason
    ):
        raise HTTPException(403, decision.reason)
    if decision.status in ("pin_required", "held"):
        return JSONResponse(
            {"status": decision.status, "payment_id": str(intent.payment_id)}, 202
        )
    return settle(intent, authorization.signature, decision.approval, intent.expires_at)


def decide(db, authorization, stored):
    intent = authorization.intent
    problem = find_problem(db, authorization, stored["payload"])
    if problem:
        return Decision("blocked", problem)
    score, reasons = None, None
    if stored["status"] != "approved":
        score, reasons = score_intent(db, intent)
        if score > VERIFY_UP_TO:
            return Decision("held", score=score, reasons=reasons)
        if score > ALLOW_UP_TO:
            if authorization.pin is None:
                return Decision("pin_required", score=score, reasons=reasons)
            problem = check_pin(db, intent.from_account, authorization.pin)
            if problem:
                return Decision("pin_required", problem, score, reasons)
    approval = approve(intent, intent.expires_at)
    return Decision("approved", score=score, reasons=reasons, approval=approval)


def find_problem(db, authorization, stored):
    intent = authorization.intent
    if intent.model_dump(mode="json") != stored:
        return "payment details were changed"
    if intent.expires_at < time.time():
        return "payment expired"
    key = device_key(db, intent.device_id, intent.from_account)
    if key is None:
        return "unknown device"
    if not verify(key, authorization.signature, device_message(intent)):
        return "invalid device signature"
    return None
