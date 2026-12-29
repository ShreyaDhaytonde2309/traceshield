from uuid import UUID

from common.db import connect
from fastapi import FastAPI, HTTPException
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, Field

app = FastAPI(title="network")


class Settlement(BaseModel):
    id: UUID
    from_account: str
    to_account: str
    amount_paise: int = Field(strict=True, gt=0, le=10**12)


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
    if settlement.from_account == settlement.to_account:
        raise HTTPException(422, "accounts must differ")
    try:
        with connect() as db:
            return apply_settlement(db, settlement)
    except UniqueViolation:
        raise HTTPException(409, "transfer id already used")


def apply_settlement(db, settlement):
    numbers = [settlement.from_account, settlement.to_account]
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
        (settlement.id,),
    ).fetchone()
    if existing:
        same = all(
            existing[field] == getattr(settlement, field)
            for field in ("from_account", "to_account", "amount_paise")
        )
        if not same:
            raise HTTPException(409, "transfer id already used")
        return existing
    if balances[settlement.from_account] < settlement.amount_paise:
        raise HTTPException(409, "insufficient funds")
    db.execute(
        "UPDATE network.accounts SET balance_paise = balance_paise - %s "
        "WHERE number = %s",
        (settlement.amount_paise, settlement.from_account),
    )
    db.execute(
        "UPDATE network.accounts SET balance_paise = balance_paise + %s "
        "WHERE number = %s",
        (settlement.amount_paise, settlement.to_account),
    )
    return db.execute(
        "INSERT INTO network.transfers (id, from_account, to_account, amount_paise) "
        "VALUES (%s, %s, %s, %s) "
        "RETURNING id, from_account, to_account, amount_paise, settled_at",
        (
            settlement.id,
            settlement.from_account,
            settlement.to_account,
            settlement.amount_paise,
        ),
    ).fetchone()
