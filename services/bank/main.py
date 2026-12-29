import secrets
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID, uuid4

from bank.seed import seed_customers
from common.app import create_app
from common.calls import call_service
from common.db import connect, open_pool
from common.events import record_event, reference
from common.passwords import hash_password, hash_token, verify_password
from common.transfers import public_view
from fastapi import Depends, Header, HTTPException
from limits import parse
from limits.storage import MemoryStorage
from limits.strategies import FixedWindowRateLimiter
from pydantic import BaseModel, Field


@asynccontextmanager
async def lifespan(app):
    open_pool()
    seed_customers()
    yield


app = create_app("bank", lifespan)

UNKNOWN_USER_HASH = hash_password(secrets.token_hex(16))
SIGN_IN_LIMIT = parse("5/minute")
sign_ins = FixedWindowRateLimiter(MemoryStorage())


class Credentials(BaseModel):
    name: str = Field(pattern=r"^[A-Za-z0-9]{1,50}$")
    password: str = Field(max_length=100)


class Payee(BaseModel):
    account_number: str = Field(pattern=r"^[0-9]{12}$")


class Device(BaseModel):
    public_key: str = Field(pattern=r"^[A-Za-z0-9+/]{43}=$")


class Payment(BaseModel):
    to_account: str = Field(pattern=r"^[0-9]{12}$")
    amount_paise: int = Field(strict=True, gt=0, le=10**12)
    device_id: UUID


def bearer_hash(authorization: Annotated[str, Header()] = ""):
    return hash_token(authorization.removeprefix("Bearer "))


Token = Annotated[str, Depends(bearer_hash)]


def current_customer(token_hash: Token):
    with connect() as db:
        customer = db.execute(
            "SELECT c.id, c.name, c.account_number FROM bank.sessions s "
            "JOIN bank.customers c ON c.id = s.customer_id "
            "WHERE s.token_hash = %s AND s.expires_at > now()",
            (token_hash,),
        ).fetchone()
    if customer is None:
        raise HTTPException(401, "not signed in")
    return customer


Customer = Annotated[dict, Depends(current_customer)]


def call_network(method, path):
    return call_service("NETWORK_URL", method, path)


@app.post("/sessions", status_code=201)
def sign_in(credentials: Credentials):
    name_ref = reference(credentials.name)
    if not sign_ins.hit(SIGN_IN_LIMIT, credentials.name):
        record_event("sign_in_limited", name_ref=name_ref)
        raise HTTPException(429, "too many attempts, try again in a minute")
    with connect() as db:
        customer = db.execute(
            "SELECT id, password_hash FROM bank.customers WHERE name = %s",
            (credentials.name,),
        ).fetchone()
        stored = customer["password_hash"] if customer else UNKNOWN_USER_HASH
        if not verify_password(credentials.password, stored) or not customer:
            record_event("sign_in_refused", name_ref=name_ref)
            raise HTTPException(401, "wrong name or password")
        token = secrets.token_urlsafe(32)
        db.execute("DELETE FROM bank.sessions WHERE expires_at <= now()")
        db.execute(
            "INSERT INTO bank.sessions (token_hash, customer_id, expires_at) "
            "VALUES (%s, %s, now() + interval '30 minutes')",
            (hash_token(token), customer["id"]),
        )
    sign_ins.clear(SIGN_IN_LIMIT, credentials.name)
    return {"token": token}


@app.delete("/sessions", status_code=204, dependencies=[Depends(current_customer)])
def sign_out(token_hash: Token):
    with connect() as db:
        db.execute("DELETE FROM bank.sessions WHERE token_hash = %s", (token_hash,))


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
