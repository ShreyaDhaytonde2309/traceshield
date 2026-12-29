import os

from bank.security import hash_password
from common.db import connect

CUSTOMERS = [
    ("asha", "100000000001"),
    ("ravi", "100000000002"),
    ("meera", "200000000001"),
]


def seed_customers():
    password = os.environ["DEMO_PASSWORD"]
    with connect() as db:
        for name, account_number in CUSTOMERS:
            db.execute(
                "INSERT INTO bank.customers (name, password_hash, account_number) "
                "VALUES (%s, %s, %s) ON CONFLICT (name) DO NOTHING",
                (name, hash_password(password), account_number),
            )
