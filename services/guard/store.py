from dataclasses import dataclass

from psycopg.types.json import Jsonb


@dataclass
class Decision:
    status: str
    reason: str | None = None
    score: int | None = None
    reasons: list | None = None
    approval: str | None = None
    refused: bool = False
    reported_by_banks: int = 0


def lock_intent(db, payment_id):
    return db.execute(
        "SELECT payload, status, device_signature FROM guard.intents "
        "WHERE id = %s FOR UPDATE",
        (payment_id,),
    ).fetchone()


def set_status(db, payment_id, status):
    db.execute(
        "UPDATE guard.intents SET status = %s WHERE id = %s",
        (status, payment_id),
    )


def record(db, payment_id, decision, device_signature):
    db.execute(
        "UPDATE guard.intents SET status = %s, "
        "device_signature = COALESCE(%s, device_signature) WHERE id = %s",
        (decision.status, device_signature, payment_id),
    )
    db.execute(
        "INSERT INTO guard.decisions "
        "(intent_id, outcome, reason, score, reasons, signature) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        (
            payment_id,
            decision.status,
            decision.reason,
            decision.score,
            Jsonb(decision.reasons),
            decision.approval,
        ),
    )
