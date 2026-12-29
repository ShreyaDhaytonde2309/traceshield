import hmac
import os
import time
from typing import Annotated, Literal
from uuid import UUID

from common.db import connect
from common.devices import device_key
from common.signing import Intent
from fastapi import APIRouter, Depends, Header, HTTPException
from guard.settlement import APPROVAL_LIFETIME_SECONDS, approve, resolve, settle
from guard.store import Decision, lock_intent, record, set_status
from pydantic import BaseModel


def require_reviewer(authorization: Annotated[str, Header()] = ""):
    expected = "Bearer " + os.environ["REVIEW_TOKEN"]
    if not hmac.compare_digest(authorization.encode(), expected.encode()):
        raise HTTPException(401, "reviewer token required")


router = APIRouter(prefix="/reviews", dependencies=[Depends(require_reviewer)])


class Review(BaseModel):
    action: Literal["release", "reject"]


@router.get("")
def list_held_payments():
    with connect() as db:
        return db.execute(
            "SELECT i.payload, i.status, d.reason, d.score, d.reasons, d.decided_at "
            "FROM guard.intents i JOIN LATERAL ("
            "SELECT reason, score, reasons, decided_at FROM guard.decisions "
            "WHERE intent_id = i.id AND outcome IN ('held', 'panic_approved') "
            "ORDER BY id LIMIT 1) d ON true "
            "WHERE i.status IN ('held', 'releasing', 'panic_approved', 'panic_held') "
            "ORDER BY i.status IN ('panic_approved', 'panic_held') DESC, d.decided_at"
        ).fetchall()


@router.post("/{payment_id}")
def review_payment(payment_id: UUID, review: Review):
    allowed = ["held", "panic_held"]
    allowed.append("releasing" if review.action == "release" else "panic_approved")
    with connect() as db:
        stored = lock_intent(db, payment_id)
        if stored is None:
            raise HTTPException(404, "payment not found")
        if stored["status"] not in allowed:
            raise HTTPException(409, f"payment is {stored['status']}")
        intent = Intent.model_validate(stored["payload"])
        signature = stored["device_signature"]
        reserved = stored["status"] == "panic_held"
        if review.action == "reject":
            if stored["status"] in ("panic_held", "panic_approved"):
                return_reserved_money(payment_id)
            decision = Decision("rejected", "rejected by reviewer")
            record(db, payment_id, decision, signature)
            return {"status": "rejected", "payment_id": payment_id}
        if reserved:
            transfer = resolve(payment_id, "release")
            decision = Decision("settled", "released by reviewer")
            record(db, payment_id, decision, signature)
            return transfer
        if device_key(db, intent.device_id, intent.from_account) is None:
            raise HTTPException(409, "device no longer registered")
        valid_until = int(time.time()) + APPROVAL_LIFETIME_SECONDS
        approval = approve(intent, valid_until, "allow")
        decision = Decision("releasing", "released by reviewer", approval=approval)
        record(db, payment_id, decision, signature)
    try:
        return settle(intent, signature, approval, valid_until, "allow")
    except HTTPException as error:
        if error.status_code < 500:
            with connect() as db:
                set_status(db, payment_id, "held")
        raise


def return_reserved_money(payment_id):
    try:
        resolve(payment_id, "reverse")
    except HTTPException as error:
        if error.status_code != 404:
            raise
