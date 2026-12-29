import secrets
import time
from contextlib import asynccontextmanager
from uuid import UUID, uuid4

from common.app import create_app
from common.auth import require_service
from common.db import connect, open_pool
from common.devices import device_key
from common.events import record_event
from common.signing import SIGNATURE_PATTERN, Intent, device_message, verify
from fastapi import Depends, HTTPException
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
OPEN_STATUSES = ("pending", "confirm_required", "approved", "panic_approved")


@asynccontextmanager
async def lifespan(app):
    open_pool()
    seed_pins()
    yield


app = create_app("guard", lifespan)
app.include_router(reviews.router)


class IntentRequest(BaseModel):
    from_account: str = Field(pattern=r"^[0-9]{12}$")
    to_account: str = Field(pattern=r"^[0-9]{12}$")
    amount_paise: int = Field(strict=True, gt=0, le=10**12)
    device_id: UUID


class Authorization(BaseModel):
    intent: Intent
    signature: str = Field(pattern=SIGNATURE_PATTERN)
    pin: str = Field(pattern=r"^\d{6}$")
    confirmed: bool = False


@app.post("/intents", status_code=201, dependencies=[Depends(require_service)])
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
        if stored["status"] not in OPEN_STATUSES:
            status = stored["status"].replace("panic_held", "settled")
            raise HTTPException(409, f"payment already {status}")
        decision = decide(db, authorization, stored)
        signature = None if decision.refused else authorization.signature
        record(db, intent.payment_id, decision, signature)
    if decision.refused:
        record_event(
            "payment_refused", payment=intent.payment_id, reason=decision.reason
        )
        raise HTTPException(403, decision.reason)
    if decision.status in ("confirm_required", "held"):
        if decision.status == "held":
            record_event("payment_held", payment=intent.payment_id)
        body = {
            "status": decision.status,
            "payment_id": str(intent.payment_id),
            "reported_by_banks": decision.reported_by_banks,
        }
        return JSONResponse(body, 202)
    outcome = "allow"
    if decision.status == "panic_approved":
        outcome = "hold"
        record_event("panic_pin_used", payment=intent.payment_id)
    return settle(
        intent,
        authorization.signature,
        decision.approval,
        intent.expires_at,
        outcome,
    )


def decide(db, authorization, stored):
    intent = authorization.intent
    status = stored["status"]
    problem = find_problem(db, authorization, stored["payload"])
    if problem:
        kept = status if status in ("approved", "panic_approved") else "blocked"
        return Decision(kept, problem, refused=True)
    pin_kind, problem = check_pin(intent.from_account, authorization.pin)
    if problem:
        return Decision(status, problem, refused=True)
    score, reasons, reported = None, None, 0
    if status not in ("approved", "panic_approved"):
        score, reasons, reported = score_intent(db, intent)
    if pin_kind == "panic" or status == "panic_approved":
        approval = approve(intent, intent.expires_at, "hold")
        return Decision("panic_approved", "panic PIN used", score, reasons, approval)
    if score is not None and score > VERIFY_UP_TO:
        return Decision(
            "held", score=score, reasons=reasons, reported_by_banks=reported
        )
    if score is not None and score > ALLOW_UP_TO and not authorization.confirmed:
        return Decision(
            "confirm_required",
            score=score,
            reasons=reasons,
            reported_by_banks=reported,
        )
    approval = approve(intent, intent.expires_at, "allow")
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
