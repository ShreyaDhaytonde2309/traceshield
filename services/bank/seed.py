import os

from common.db import connect
from common.demo import DEMO_CUSTOMERS
from common.passwords import hash_password


def seed_customers():
    password = os.environ["DEMO_PASSWORD"]
    with connect() as db:
        for name, account_number in DEMO_CUSTOMERS:
            db.execute(
                "INSERT INTO bank.customers (name, password_hash, account_number) "
                "VALUES (%s, %s, %s) ON CONFLICT (name) DO NOTHING",
                (name, hash_password(password), account_number),
            )
