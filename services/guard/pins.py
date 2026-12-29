import os

from common.db import connect
from common.demo import DEMO_CUSTOMERS
from common.passwords import hash_password, verify_password

MAX_FAILED_ATTEMPTS = 5


def seed_pins():
    pin = os.environ["DEMO_PIN"]
    with connect() as db:
        for _, account_number in DEMO_CUSTOMERS:
            db.execute(
                "INSERT INTO guard.pins (account_number, pin_hash) "
                "VALUES (%s, %s) ON CONFLICT (account_number) DO NOTHING",
                (account_number, hash_password(pin)),
            )


def check_pin(db, account_number, pin):
    stored = db.execute(
        "SELECT pin_hash, failed_attempts FROM guard.pins "
        "WHERE account_number = %s FOR UPDATE",
        (account_number,),
    ).fetchone()
    if stored is None:
        return "no PIN set"
    if stored["failed_attempts"] >= MAX_FAILED_ATTEMPTS:
        return "PIN locked"
    correct = verify_password(pin, stored["pin_hash"])
    db.execute(
        "UPDATE guard.pins SET failed_attempts = %s WHERE account_number = %s",
        (0 if correct else stored["failed_attempts"] + 1, account_number),
    )
    return None if correct else "wrong PIN"
