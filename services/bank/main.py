import os
import secrets
import time
from contextlib import asynccontextmanager
from threading import Lock
from typing import Annotated
from uuid import UUID, uuid4

import httpx
from bank.seed import seed_customers
from common.db import connect
from common.passwords import hash_password, hash_token, verify_password
from common.transfers import public_view
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field


@asynccontextmanager
async def lifespan(app):
    seed_customers()
    yield


app = FastAPI(title="bank", lifespan=lifespan)

UNKNOWN_USER_HASH = hash_password(secrets.token_hex(16))
MAX_SIGN_IN_ATTEMPTS = 5
SIGN_IN_WINDOW_SECONDS = 60
sign_in_attempts = {}
sign_in_lock = Lock()


class Credentials(BaseModel):
    name: str = Field(pattern=r"^[A-Za-z0-9]{1,50}$")
    password: str = Field(max_length=100)


class Payee(BaseModel):
    account_number: str = Field(pattern=r"^\d{12}$")


class Device(BaseModel):
    public_key: str = Field(pattern=r"^[A-Za-z0-9+/]{43}=$")


class Payment(BaseModel):
    to_account: str = Field(pattern=r"^\d{12}$")
    amount_paise: int = Field(strict=True, gt=0, le=10**12)
    device_id: UUID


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


def call_service(variable, method, path, **options):
    try:
        response = httpx.request(
            method, os.environ[variable] + path, timeout=10, **options
        )
    except httpx.HTTPError:
        raise HTTPException(503, "service unavailable")
    if response.is_error:
        raise HTTPException(response.status_code, response.json()["detail"])
    return response.json()


def call_network(method, path):
    return call_service("NETWORK_URL", method, path)


@app.get("/health")
def health():
    return {"service": "bank", "status": "ok"}


def count_sign_in(name):
    now = time.monotonic()
    with sign_in_lock:
        for other, (_, since) in list(sign_in_attempts.items()):
            if now - since >= SIGN_IN_WINDOW_SECONDS:
                del sign_in_attempts[other]
        attempts, since = sign_in_attempts.get(name, (0, now))
        if attempts >= MAX_SIGN_IN_ATTEMPTS:
            raise HTTPException(429, "too many attempts, try again in a minute")
        sign_in_attempts[name] = (attempts + 1, since)


def clear_sign_in(name):
    with sign_in_lock:
        sign_in_attempts.pop(name, None)


@app.post("/sessions", status_code=201)
def sign_in(credentials: Credentials):
    count_sign_in(credentials.name)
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
    clear_sign_in(credentials.name)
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
    transfers = call_network("GET", f"/accounts/{customer['account_number']}/transfers")
    return [public_view(transfer) for transfer in transfers]


@app.post("/devices", status_code=201)
def register_device(device: Device, customer: Customer):
    with connect() as db:
        return db.execute(
            "INSERT INTO bank.devices (id, customer_id, public_key) "
            "VALUES (%s, %s, %s) RETURNING id, registered_at",
            (uuid4(), customer["id"], device.public_key),
        ).fetchone()


@app.post("/intents", status_code=201)
def create_intent(payment: Payment, customer: Customer):
    with connect() as db:
        payee = db.execute(
            "SELECT 1 FROM bank.payees WHERE customer_id = %s AND account_number = %s",
            (customer["id"], payment.to_account),
        ).fetchone()
    if payee is None:
        raise HTTPException(422, "add the payee first")
    return call_service(
        "GUARD_URL",
        "POST",
        "/intents",
        json={
            "from_account": customer["account_number"],
            **payment.model_dump(mode="json"),
        },
    )
