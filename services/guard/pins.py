import os
import re

from common.db import connect, connect_alone
from common.demo import DEMO_CUSTOMERS
from common.events import record_event, reference
from common.passwords import hash_password, verify_password

MAX_FAILED_ATTEMPTS = 5


def seed_pins():
    pin = os.environ["DEMO_PIN"]
    panic_pin = os.environ["DEMO_PANIC_PIN"]
    if not all(re.fullmatch(r"\d{6}", value) for value in (pin, panic_pin)):
        raise RuntimeError("demo PINs must be 6 digits")
    if pin == panic_pin:
        raise RuntimeError("DEMO_PIN and DEMO_PANIC_PIN must differ")
    with connect() as db:
        for _, account_number in DEMO_CUSTOMERS:
            db.execute(
                "INSERT INTO guard.pins (account_number, pin_hash, panic_pin_hash) "
                "VALUES (%s, %s, %s) ON CONFLICT (account_number) DO NOTHING",
                (account_number, hash_password(pin), hash_password(panic_pin)),
            )


def check_pin(account_number, pin):
    with connect_alone() as db:
        stored = db.execute(
            "SELECT pin_hash, panic_pin_hash, failed_attempts FROM guard.pins "
            "WHERE account_number = %s FOR UPDATE",
            (account_number,),
        ).fetchone()
        if stored is None:
            return None, "no PIN set"
        if stored["failed_attempts"] >= MAX_FAILED_ATTEMPTS:
            record_event("pin_locked", account_ref=reference(account_number))
            return None, "PIN locked"
        normal = verify_password(pin, stored["pin_hash"])
        panic = verify_password(pin, stored["panic_pin_hash"])
        db.execute(
            "UPDATE guard.pins SET failed_attempts = %s WHERE account_number = %s",
            (
                0 if normal or panic else stored["failed_attempts"] + 1,
                account_number,
            ),
        )
    if panic:
        return "panic", None
    if normal:
        return "normal", None
    return None, "wrong PIN"
