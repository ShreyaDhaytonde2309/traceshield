import os
import secrets
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

import httpx
from bank.security import hash_password, hash_token, verify_password
from bank.seed import seed_customers
from common.db import connect
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field


@asynccontextmanager
async def lifespan(app):
    seed_customers()
    yield


app = FastAPI(title="bank", lifespan=lifespan)

UNKNOWN_USER_HASH = hash_password(secrets.token_hex(16))


class Credentials(BaseModel):
    name: str = Field(max_length=50)
    password: str = Field(max_length=100)


class Payee(BaseModel):
    account_number: str = Field(pattern=r"^\d{12}$")


class Transfer(BaseModel):
    id: UUID
    to_account: str = Field(pattern=r"^\d{12}$")
    amount_paise: int = Field(strict=True, gt=0, le=10**12)


def current_customer(authorization: Annotated[str, Header()] = ""):
    token = authorization.removeprefix("Bearer ")
    with connect() as db:
        customer = db.execute(
            "SELECT c.id, c.name, c.account_number FROM bank.sessions s "
            "JOIN bank.customers c ON c.id = s.customer_id "
            "WHERE s.token_hash = %s AND s.expires_at > now()",
            (hash_token(token),),
        ).fetchone()
    if customer is None:
        raise HTTPException(401, "not signed in")
    return customer


Customer = Annotated[dict, Depends(current_customer)]


def call_network(method, path, **options):
    try:
        response = httpx.request(
            method, os.environ["NETWORK_URL"] + path, timeout=10, **options
        )
    except httpx.HTTPError:
        raise HTTPException(503, "payment network unavailable")
    if response.is_error:
        raise HTTPException(response.status_code, response.json()["detail"])
    return response.json()


@app.get("/health")
def health():
    return {"service": "bank", "status": "ok"}


@app.post("/sessions", status_code=201)
def sign_in(credentials: Credentials):
    with connect() as db:
        customer = db.execute(
            "SELECT id, password_hash FROM bank.customers WHERE name = %s",
            (credentials.name,),
        ).fetchone()
        stored = customer["password_hash"] if customer else UNKNOWN_USER_HASH
        if not verify_password(credentials.password, stored) or not customer:
            raise HTTPException(401, "wrong name or password")
        token = secrets.token_urlsafe(32)
        db.execute(
            "INSERT INTO bank.sessions (token_hash, customer_id, expires_at) "
            "VALUES (%s, %s, now() + interval '30 minutes')",
            (hash_token(token), customer["id"]),
        )
    return {"token": token}


@app.get("/account")
def my_account(customer: Customer):
    return call_network("GET", f"/accounts/{customer['account_number']}")


@app.get("/payees")
def list_payees(customer: Customer):
    with connect() as db:
        return db.execute(
            "SELECT account_number, added_at FROM bank.payees "
            "WHERE customer_id = %s ORDER BY added_at",
            (customer["id"],),
        ).fetchall()


@app.post("/payees", status_code=201)
def add_payee(payee: Payee, customer: Customer):
    if payee.account_number == customer["account_number"]:
        raise HTTPException(422, "cannot add own account")
    call_network("GET", f"/accounts/{payee.account_number}")
    with connect() as db:
        db.execute(
            "INSERT INTO bank.payees (customer_id, account_number) "
            "VALUES (%s, %s) ON CONFLICT DO NOTHING",
            (customer["id"], payee.account_number),
        )
    return payee


@app.get("/transfers")
def list_transfers(customer: Customer):
    return call_network("GET", f"/accounts/{customer['account_number']}/transfers")


@app.post("/transfers")
def make_transfer(transfer: Transfer, customer: Customer):
    with connect() as db:
        payee = db.execute(
            "SELECT 1 FROM bank.payees WHERE customer_id = %s AND account_number = %s",
            (customer["id"], transfer.to_account),
        ).fetchone()
    if payee is None:
        raise HTTPException(422, "add the payee first")
    return call_network(
        "POST",
        "/settlements",
        json={
            "id": str(transfer.id),
            "from_account": customer["account_number"],
            "to_account": transfer.to_account,
            "amount_paise": transfer.amount_paise,
        },
    )
