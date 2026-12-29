import logging
from typing import Literal
from uuid import UUID

from common.auth import require_reviewer
from common.db import connect
from common.events import record_event
from common.ledger import LEDGER_ERRORS
from fastapi import APIRouter, Depends, HTTPException
from network.alerts import sync_alerts
from network.tags import (
    ACTIVE,
    add_tags,
    case_tags,
    lock_money,
    locked_lookup,
)
from network.trail import CASH_ACCOUNT, describe, follow
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, Field

router = APIRouter(prefix="/cases", dependencies=[Depends(require_reviewer)])

TRANSFER_COLUMNS = "id, from_account, to_account, amount_paise, settled_at, status"
CASE_COLUMNS = "id, transfer_id, amount_paise, status, opened_at"

log = logging.getLogger("uvicorn.error")


class NewCase(BaseModel):
    transfer_id: UUID
    amount_paise: int | None = Field(default=None, strict=True, gt=0)


class CaseReview(BaseModel):
    action: Literal["confirm", "release"]
    account_number: str | None = Field(default=None, pattern=r"^\d{12}$")


def find_transfer(db, transfer_id):
    return db.execute(
        f"SELECT {TRANSFER_COLUMNS} FROM network.transfers WHERE id = %s",
        (transfer_id,),
    ).fetchone()


def find_case(db, case_id):
    case = db.execute(
        f"SELECT {CASE_COLUMNS} FROM network.cases WHERE id = %s", (case_id,)
    ).fetchone()
    if case is None:
        raise HTTPException(404, "case not found")
    return case


def follow_case(db, case):
    reported = find_transfer(db, case["transfer_id"])
    later = db.execute(
        f"SELECT {TRANSFER_COLUMNS} FROM network.transfers "
        "WHERE status = 'settled' AND settled_at >= %s AND id <> %s "
        "ORDER BY settled_at, id",
        (reported["settled_at"], reported["id"]),
    ).fetchall()
    locked = locked_lookup(case_tags(db, case["id"]), case["opened_at"])
    graph, holdings = follow(reported, later, case["amount_paise"], locked)
    return reported["from_account"], graph, holdings


@router.post("", status_code=201)
def open_case(new: NewCase):
    try:
        with connect() as db:
            lock_money(db, exclusive=True)
            transfer = find_transfer(db, new.transfer_id)
            if transfer is None:
                raise HTTPException(404, "transfer not found")
            if transfer["status"] != "settled":
                raise HTTPException(409, "money has not moved")
            amount = new.amount_paise or transfer["amount_paise"]
            if amount > transfer["amount_paise"]:
                raise HTTPException(422, "amount is larger than the transfer")
            case = db.execute(
                "INSERT INTO network.cases (transfer_id, amount_paise) "
                f"VALUES (%s, %s) RETURNING {CASE_COLUMNS}",
                (new.transfer_id, amount),
            ).fetchone()
            victim, _, holdings = follow_case(db, case)
            holdings.pop(victim, None)
            holdings.pop(CASH_ACCOUNT, None)
            add_tags(db, case["id"], holdings)
            return {**case, "tags": case_tags(db, case["id"])}
    except UniqueViolation:
        raise HTTPException(409, "a case is already open for this transfer") from None


@router.get("")
def list_cases():
    with connect() as db:
        return db.execute(
            "SELECT c.id, c.amount_paise, c.status, c.opened_at, "
            "t.from_account, t.to_account FROM network.cases c "
            "JOIN network.transfers t ON t.id = c.transfer_id "
            "ORDER BY c.id DESC LIMIT 100"
        ).fetchall()


@router.get("/reportable")
def list_reportable():
    with connect() as db:
        return db.execute(
            "SELECT t.id, t.from_account, t.to_account, t.amount_paise, t.settled_at "
            "FROM network.transfers t "
            "LEFT JOIN network.cases c ON c.transfer_id = t.id "
            "WHERE t.status = 'settled' AND c.id IS NULL AND t.to_account <> %s "
            "ORDER BY t.settled_at DESC LIMIT 15",
            (CASH_ACCOUNT,),
        ).fetchall()


@router.get("/{case_id}/trail")
def get_trail(case_id: int):
    with connect() as db:
        lock_money(db)
        case = find_case(db, case_id)
        victim, graph, holdings = follow_case(db, case)
        tags = case_tags(db, case_id)
        bank_codes = {
            row["number"]: row["bank_code"]
            for row in db.execute(
                "SELECT number, bank_code FROM network.accounts"
            ).fetchall()
        }
    return {
        **case,
        "victim_account": victim,
        "tags": tags,
        **describe(graph, holdings, victim, bank_codes),
    }


@router.post("/{case_id}/review")
def review_case(case_id: int, review: CaseReview):
    if review.action == "confirm":
        change = "status = 'confirmed'"
        allowed = "status = 'held' AND expires_at > clock_timestamp()"
    else:
        change = "status = 'released', released_at = clock_timestamp()"
        allowed = ACTIVE
    with connect() as db:
        lock_money(db, exclusive=True)
        find_case(db, case_id)
        updated = db.execute(
            f"UPDATE network.tags SET {change} WHERE case_id = %s AND {allowed} "
            "AND (%s::text IS NULL OR account_number = %s)",
            (case_id, review.account_number, review.account_number),
        ).rowcount
        if not updated:
            raise HTTPException(409, f"no held money to {review.action}")
        case = db.execute(
            "UPDATE network.cases SET status = CASE "
            "WHEN EXISTS (SELECT 1 FROM network.tags "
            "WHERE case_id = %s AND status = 'confirmed') THEN 'confirmed' "
            f"WHEN EXISTS (SELECT 1 FROM network.tags WHERE case_id = %s AND {ACTIVE}) "
            "THEN 'open' ELSE 'closed' END "
            f"WHERE id = %s RETURNING {CASE_COLUMNS}",
            (case_id, case_id, case_id),
        ).fetchone()
        tags = case_tags(db, case_id)
    record_event("case_decision", case=case_id, action=review.action)
    return {**case, "tags": tags, **share_alerts(case_id)}


def share_alerts(case_id):
    try:
        return {"ledger": "updated", "flagged_accounts": sync_alerts(case_id)}
    except LEDGER_ERRORS:
        log.warning("shared alerts were not updated for case %s", case_id)
        return {"ledger": "unavailable", "flagged_accounts": None}


@router.post("/{case_id}/alerts")
def republish_alerts(case_id: int):
    with connect() as db:
        find_case(db, case_id)
    return share_alerts(case_id)
