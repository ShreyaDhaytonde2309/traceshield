import time
from contextlib import asynccontextmanager
from typing import Annotated, Literal
from uuid import UUID

from common.app import create_app
from common.auth import require_service
from common.db import connect, open_pool
from common.devices import device_key
from common.events import record_event
from common.signing import (
    SIGNATURE_PATTERN,
    Intent,
    approval_message,
    device_message,
    guard_public_key,
    resolution_message,
    verify,
)
from fastapi import Depends, HTTPException, Path
from network import cases, evidence
from network.tags import held_amount, lock_money
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, Field

COLUMNS = "id, from_account, to_account, amount_paise, settled_at, status"

AccountNumber = Annotated[str, Path(pattern=r"^[0-9]{12}$")]
SERVICE_ONLY = [Depends(require_service)]


@asynccontextmanager
async def lifespan(app):
    open_pool()
    yield


app = create_app("network", lifespan)
app.include_router(cases.router)
app.include_router(evidence.router)


class Settlement(BaseModel):
    intent: Intent
    outcome: Literal["allow", "hold"]
    valid_until: int = Field(strict=True)
    device_signature: str = Field(pattern=SIGNATURE_PATTERN)
    guard_signature: str = Field(pattern=SIGNATURE_PATTERN)


class Resolution(BaseModel):
    action: Literal["release", "reverse"]
    valid_until: int = Field(strict=True)
    guard_signature: str = Field(pattern=SIGNATURE_PATTERN)


@app.get("/accounts/{number}", dependencies=SERVICE_ONLY)
def get_account(number: AccountNumber):
    with connect() as db:
        account = db.execute(
            "SELECT number, bank_code, balance_paise FROM network.accounts "
            "WHERE number = %s",
            (number,),
        ).fetchone()
        if account is None:
            raise HTTPException(404, "account not found")
        held = min(held_amount(db, number), account["balance_paise"])
    return {**account, "held_paise": held}


@app.get("/accounts/{number}/transfers", dependencies=SERVICE_ONLY)
def get_transfers(number: AccountNumber):
    with connect() as db:
        return db.execute(
            f"SELECT {COLUMNS} FROM network.transfers "
            "WHERE (from_account = %s AND status <> 'reversed') "
            "OR (to_account = %s AND status = 'settled') "
            "ORDER BY settled_at DESC LIMIT 100",
            (number, number),
        ).fetchall()


@app.post("/settlements")
def settle(settlement: Settlement):
    if settlement.intent.from_account == settlement.intent.to_account:
        raise HTTPException(422, "accounts must differ")
    try:
        with connect() as db:
            check_signatures(db, settlement)
            return apply_settlement(db, settlement)
    except UniqueViolation:
        raise HTTPException(409, "transfer id already used") from None
    except HTTPException as error:
        record_event(
            "settlement_refused",
            payment=settlement.intent.payment_id,
            reason=error.detail,
        )
        raise


@app.post("/transfers/{payment_id}/resolve")
def resolve(payment_id: UUID, resolution: Resolution):
    if resolution.valid_until < time.time():
        raise HTTPException(403, "approval expired")
    message = resolution_message(payment_id, resolution.action, resolution.valid_until)
    if not verify(guard_public_key(), resolution.guard_signature, message):
        raise HTTPException(403, "invalid guard signature")
    with connect() as db:
        lock_money(db)
        return apply_resolution(db, payment_id, resolution.action)


def check_signatures(db, settlement):
    intent = settlement.intent
    if settlement.valid_until < time.time():
        raise HTTPException(403, "approval expired")
    key = device_key(db, intent.device_id, intent.from_account)
    if key is None or not verify(
        key, settlement.device_signature, device_message(intent)
    ):
        raise HTTPException(403, "invalid device signature")
    message = approval_message(intent, settlement.valid_until, settlement.outcome)
    if not verify(guard_public_key(), settlement.guard_signature, message):
        raise HTTPException(403, "invalid guard signature")


def lock_accounts(db, from_account, to_account):
    rows = db.execute(
        "SELECT number, balance_paise FROM network.accounts "
        "WHERE number = ANY(%s) ORDER BY number FOR UPDATE",
        ([from_account, to_account],),
    ).fetchall()
    if len(rows) != 2:
        raise HTTPException(404, "account not found")
    return {row["number"]: row["balance_paise"] for row in rows}


def change_balance(db, account_number, amount_paise):
    db.execute(
        "UPDATE network.accounts SET balance_paise = balance_paise + %s "
        "WHERE number = %s",
        (amount_paise, account_number),
    )


def apply_settlement(db, settlement):
    intent = settlement.intent
    lock_money(db)
    balances = lock_accounts(db, intent.from_account, intent.to_account)
    existing = db.execute(
        f"SELECT {COLUMNS} FROM network.transfers WHERE id = %s",
        (intent.payment_id,),
    ).fetchone()
    if existing:
        same = all(
            existing[field] == getattr(intent, field)
            for field in ("from_account", "to_account", "amount_paise")
        )
        if not same:
            raise HTTPException(409, "transfer id already used")
        return existing
    if balances[intent.from_account] < intent.amount_paise:
        raise HTTPException(409, "insufficient funds")
    free = balances[intent.from_account] - held_amount(db, intent.from_account)
    if free < intent.amount_paise:
        raise HTTPException(409, "part of the balance is held for review")
    status = "held" if settlement.outcome == "hold" else "settled"
    change_balance(db, intent.from_account, -intent.amount_paise)
    if status == "settled":
        change_balance(db, intent.to_account, intent.amount_paise)
    return db.execute(
        "INSERT INTO network.transfers "
        "(id, from_account, to_account, amount_paise, status) "
        f"VALUES (%s, %s, %s, %s, %s) RETURNING {COLUMNS}",
        (
            intent.payment_id,
            intent.from_account,
            intent.to_account,
            intent.amount_paise,
            status,
        ),
    ).fetchone()


def apply_resolution(db, payment_id, action):
    target = "settled" if action == "release" else "reversed"
    transfer = db.execute(
        f"SELECT {COLUMNS} FROM network.transfers WHERE id = %s FOR UPDATE",
        (payment_id,),
    ).fetchone()
    if transfer is None:
        raise HTTPException(404, "transfer not found")
    if transfer["status"] == target:
        return transfer
    if transfer["status"] != "held":
        raise HTTPException(409, f"transfer is {transfer['status']}")
    if action == "release" and held_amount(db, transfer["from_account"]):
        raise HTTPException(409, "the sender has money under a case")
    lock_accounts(db, transfer["from_account"], transfer["to_account"])
    owner = "to_account" if action == "release" else "from_account"
    change_balance(db, transfer[owner], transfer["amount_paise"])
    return db.execute(
        "UPDATE network.transfers SET status = %s, settled_at = clock_timestamp() "
        f"WHERE id = %s RETURNING {COLUMNS}",
        (target, payment_id),
    ).fetchone()
