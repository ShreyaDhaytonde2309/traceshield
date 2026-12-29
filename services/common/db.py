import psycopg
from psycopg.rows import dict_row


def connect():
    return psycopg.connect(row_factory=dict_row)
