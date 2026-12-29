import logging

from common.calls import call_service
from common.ledger import LEDGER_ERRORS, Registry
from guard.risk import assess

log = logging.getLogger("uvicorn.error")


def fetch_transfers(account_number):
    path = f"/accounts/{account_number}/transfers"
    return call_service("NETWORK_URL", "GET", path)


def reports_against(account_number):
    try:
        return Registry().alert_count(account_number)
    except LEDGER_ERRORS:
        log.warning("shared alerts could not be checked")
        return None


def score_intent(db, intent):
    db.execute(
        "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
        (intent.from_account,),
    )
    outgoing = [
        transfer
        for transfer in fetch_transfers(intent.from_account)
        if transfer["from_account"] == intent.from_account
        and transfer["status"] == "settled"
    ]
    known_device = db.execute(
        "SELECT 1 FROM guard.intents "
        "WHERE payload->>'device_id' = %s AND status = 'settled' LIMIT 1",
        (str(intent.device_id),),
    ).fetchone()
    recent = db.execute(
        "SELECT count(DISTINCT d.intent_id) AS total FROM guard.decisions d "
        "JOIN guard.intents i ON i.id = d.intent_id "
        "WHERE i.payload->>'from_account' = %s "
        "AND d.outcome IN ('approved', 'releasing', 'panic_approved') "
        "AND d.decided_at > now() - interval '10 minutes'",
        (intent.from_account,),
    ).fetchone()
    reported_by_banks = reports_against(intent.to_account)
    score, reasons = assess(
        amount_paise=intent.amount_paise,
        past_amounts=[transfer["amount_paise"] for transfer in outgoing],
        new_device=known_device is None,
        new_payee=intent.to_account not in {t["to_account"] for t in outgoing},
        recent_count=recent["total"],
        reported_by_banks=reported_by_banks,
    )
    return score, reasons, reported_by_banks or 0
