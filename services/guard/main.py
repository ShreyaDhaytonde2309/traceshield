import os
import secrets
import time
from uuid import UUID, uuid4

import httpx
from common.db import connect
from common.devices import device_key
from common.signing import (
    Intent,
    approval_message,
    device_message,
    guard_sign,
    verify,
)
from fastapi import FastAPI, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

INTENT_LIFETIME_SECONDS = 120

app = FastAPI(title="guard")


class IntentRequest(BaseModel):
    from_account: str
    to_account: str
    amount_paise: int = Field(strict=True, gt=0, le=10**12)
    device_id: UUID


class Authorization(BaseModel):
    intent: Intent
    signature: str = Field(max_length=200)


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
        stored = db.execute(
            "SELECT payload, status FROM guard.intents WHERE id = %s FOR UPDATE",
            (intent.payment_id,),
        ).fetchone()
        if stored is None:
            raise HTTPException(404, "payment not found")
        if stored["status"] not in ("pending", "approved"):
            raise HTTPException(409, f"payment already {stored['status']}")
        reason = find_problem(db, authorization, stored["payload"])
        approval = None if reason else guard_sign(approval_message(intent))
        status = "blocked" if reason else "approved"
        db.execute(
            "UPDATE guard.intents SET status = %s WHERE id = %s",
            (status, intent.payment_id),
        )
        db.execute(
            "INSERT INTO guard.decisions (intent_id, outcome, reason, signature) "
            "VALUES (%s, %s, %s, %s)",
            (intent.payment_id, status, reason, approval),
        )
    if reason:
        raise HTTPException(403, reason)
    transfer = settle(authorization, approval)
    with connect() as db:
        db.execute(
            "UPDATE guard.intents SET status = 'settled' WHERE id = %s",
            (intent.payment_id,),
        )
    return transfer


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


def settle(authorization, approval):
    try:
        response = httpx.post(
            os.environ["NETWORK_URL"] + "/settlements",
            json={
                "intent": authorization.intent.model_dump(mode="json"),
                "device_signature": authorization.signature,
                "guard_signature": approval,
            },
            timeout=10,
        )
    except httpx.HTTPError:
        raise HTTPException(503, "payment network unavailable")
    if response.is_error:
        raise HTTPException(response.status_code, response.json()["detail"])
    return response.json()
