from functools import lru_cache

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

SETTINGS = {
    "row_factory": dict_row,
    "connect_timeout": 5,
    "options": "-c statement_timeout=10000 -c lock_timeout=10000",
}


@lru_cache(maxsize=1)
def open_pool():
    return ConnectionPool(
        kwargs=SETTINGS,
        min_size=1,
        max_size=20,
        timeout=10,
        check=ConnectionPool.check_connection,
        open=True,
    )


def connect():
    return open_pool().connection()


def connect_alone():
    return psycopg.connect(**SETTINGS)
