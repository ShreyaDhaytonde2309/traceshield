from common.db import connect
from common.ledger import Registry

ALERT_LOCK = 20260002


def sync_alerts(case_id):
    with connect() as db:
        db.execute("SELECT pg_advisory_xact_lock(%s)", (ALERT_LOCK,))
        reporter = db.execute(
            "SELECT a.bank_code FROM network.cases c "
            "JOIN network.transfers t ON t.id = c.transfer_id "
            "JOIN network.accounts a ON a.number = t.from_account "
            "WHERE c.id = %s",
            (case_id,),
        ).fetchone()["bank_code"]
        accounts = db.execute(
            "SELECT m.account_number, EXISTS ("
            "SELECT 1 FROM network.tags g "
            "JOIN network.cases c ON c.id = g.case_id "
            "JOIN network.transfers t ON t.id = c.transfer_id "
            "JOIN network.accounts a ON a.number = t.from_account "
            "WHERE g.account_number = m.account_number "
            "AND g.status = 'confirmed' AND a.bank_code = %s) AS flagged "
            "FROM network.tags m WHERE m.case_id = %s ORDER BY m.account_number",
            (reporter, case_id),
        ).fetchall()
        registry = Registry()
        for account in accounts:
            registry.set_alert(reporter, account["account_number"], account["flagged"])
    return [row["account_number"] for row in accounts if row["flagged"]]
