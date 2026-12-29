import time

from common.db import connect
from common.devices import device_key
from common.signing import (
    Intent,
    approval_message,
    device_message,
    guard_public_key,
    verify,
)
from fastapi import FastAPI, HTTPException
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, Field

app = FastAPI(title="network")


class Settlement(BaseModel):
    intent: Intent
    valid_until: int = Field(strict=True)
    device_signature: str = Field(max_length=200)
    guard_signature: str = Field(max_length=200)


@app.get("/health")
def health():
    return {"service": "network", "status": "ok"}


@app.get("/accounts/{number}")
def get_account(number: str):
    with connect() as db:
        account = db.execute(
            "SELECT number, bank_code, balance_paise FROM network.accounts "
            "WHERE number = %s",
            (number,),
        ).fetchone()
    if account is None:
        raise HTTPException(404, "account not found")
    return account


@app.get("/accounts/{number}/transfers")
def get_transfers(number: str):
    with connect() as db:
        return db.execute(
            "SELECT id, from_account, to_account, amount_paise, settled_at "
            "FROM network.transfers WHERE from_account = %s OR to_account = %s "
            "ORDER BY settled_at DESC LIMIT 100",
            (number, number),
        ).fetchall()


@app.post("/settlements")
def settle(settlement: Settlement):
    intent = settlement.intent
    if intent.from_account == intent.to_account:
        raise HTTPException(422, "accounts must differ")
    try:
        with connect() as db:
            check_signatures(db, settlement)
            return apply_settlement(db, intent)
    except UniqueViolation:
        raise HTTPException(409, "transfer id already used")


def check_signatures(db, settlement):
    intent = settlement.intent
    if settlement.valid_until < time.time():
        raise HTTPException(403, "approval expired")
    key = device_key(db, intent.device_id, intent.from_account)
    if key is None or not verify(
        key, settlement.device_signature, device_message(intent)
    ):
        raise HTTPException(403, "invalid device signature")
    if not verify(
        guard_public_key(),
        settlement.guard_signature,
        approval_message(intent, settlement.valid_until),
    ):
        raise HTTPException(403, "invalid guard signature")


def apply_settlement(db, intent):
    numbers = [intent.from_account, intent.to_account]
    rows = db.execute(
        "SELECT number, balance_paise FROM network.accounts "
        "WHERE number = ANY(%s) ORDER BY number FOR UPDATE",
        (numbers,),
    ).fetchall()
    balances = {row["number"]: row["balance_paise"] for row in rows}
    if len(balances) != 2:
        raise HTTPException(404, "account not found")
    existing = db.execute(
        "SELECT id, from_account, to_account, amount_paise, settled_at "
        "FROM network.transfers WHERE id = %s",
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
    db.execute(
        "UPDATE network.accounts SET balance_paise = balance_paise - %s "
        "WHERE number = %s",
        (intent.amount_paise, intent.from_account),
    )
    db.execute(
        "UPDATE network.accounts SET balance_paise = balance_paise + %s "
        "WHERE number = %s",
        (intent.amount_paise, intent.to_account),
    )
    return db.execute(
        "INSERT INTO network.transfers (id, from_account, to_account, amount_paise) "
        "VALUES (%s, %s, %s, %s) "
        "RETURNING id, from_account, to_account, amount_paise, settled_at",
        (
            intent.payment_id,
            intent.from_account,
            intent.to_account,
            intent.amount_paise,
        ),
    ).fetchone()
