import os

MONEY_LOCK = 20260001
ACTIVE = (
    "(status = 'confirmed' OR (status = 'held' AND expires_at > clock_timestamp()))"
)
TAG_COLUMNS = (
    "account_number, amount_paise, expires_at, released_at, "
    "CASE WHEN status = 'held' AND expires_at <= clock_timestamp() "
    "THEN 'expired' ELSE status END AS status"
)


def lock_money(db, exclusive=False):
    function = "pg_advisory_xact_lock" if exclusive else "pg_advisory_xact_lock_shared"
    db.execute(f"SELECT {function}(%s)", (MONEY_LOCK,))


def held_amount(db, account_number):
    return db.execute(
        "SELECT COALESCE(SUM(amount_paise), 0)::bigint AS total "
        f"FROM network.tags WHERE account_number = %s AND {ACTIVE}",
        (account_number,),
    ).fetchone()["total"]


def case_tags(db, case_id):
    return db.execute(
        f"SELECT {TAG_COLUMNS} FROM network.tags WHERE case_id = %s "
        "ORDER BY amount_paise DESC, account_number",
        (case_id,),
    ).fetchall()


def add_tags(db, case_id, holdings):
    lifetime = int(os.environ.get("TAG_LIFETIME_MINUTES", "1440"))
    for account_number, amount_paise in holdings.items():
        db.execute(
            "INSERT INTO network.tags "
            "(case_id, account_number, amount_paise, expires_at) "
            "VALUES (%s, %s, %s, clock_timestamp() + make_interval(mins => %s))",
            (case_id, account_number, amount_paise, lifetime),
        )


def locked_lookup(tags, opened_at):
    by_account = {tag["account_number"]: tag for tag in tags}

    def locked(account_number, moment):
        tag = by_account.get(account_number)
        if tag is None or moment < opened_at:
            return 0
        if tag["released_at"] is not None:
            end = tag["released_at"]
        elif tag["status"] == "confirmed":
            end = None
        else:
            end = tag["expires_at"]
        return tag["amount_paise"] if end is None or moment < end else 0

    return locked
