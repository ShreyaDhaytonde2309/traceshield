from uuid import UUID

from common.auth import require_reviewer
from common.db import connect
from fastapi import APIRouter, Depends, HTTPException
from network.trail import describe, follow
from psycopg.errors import UniqueViolation
from pydantic import BaseModel, Field

router = APIRouter(prefix="/cases", dependencies=[Depends(require_reviewer)])

TRANSFER_COLUMNS = "id, from_account, to_account, amount_paise, settled_at, status"


class NewCase(BaseModel):
    transfer_id: UUID
    amount_paise: int | None = Field(default=None, strict=True, gt=0)


def find_transfer(db, transfer_id):
    return db.execute(
        f"SELECT {TRANSFER_COLUMNS} FROM network.transfers WHERE id = %s",
        (transfer_id,),
    ).fetchone()


@router.post("", status_code=201)
def open_case(case: NewCase):
    try:
        with connect() as db:
            transfer = find_transfer(db, case.transfer_id)
            if transfer is None:
                raise HTTPException(404, "transfer not found")
            if transfer["status"] != "settled":
                raise HTTPException(409, "money has not moved")
            amount = case.amount_paise or transfer["amount_paise"]
            if amount > transfer["amount_paise"]:
                raise HTTPException(422, "amount is larger than the transfer")
            return db.execute(
                "INSERT INTO network.cases (transfer_id, amount_paise) "
                "VALUES (%s, %s) "
                "RETURNING id, transfer_id, amount_paise, status, opened_at",
                (case.transfer_id, amount),
            ).fetchone()
    except UniqueViolation:
        raise HTTPException(409, "a case is already open for this transfer")


@router.get("/{case_id}/trail")
def get_trail(case_id: int):
    with connect() as db:
        case = db.execute(
            "SELECT id, transfer_id, amount_paise, status, opened_at "
            "FROM network.cases WHERE id = %s",
            (case_id,),
        ).fetchone()
        if case is None:
            raise HTTPException(404, "case not found")
        reported = find_transfer(db, case["transfer_id"])
        later = db.execute(
            f"SELECT {TRANSFER_COLUMNS} FROM network.transfers "
            "WHERE status = 'settled' AND settled_at >= %s AND id <> %s "
            "ORDER BY settled_at, id",
            (reported["settled_at"], reported["id"]),
        ).fetchall()
        bank_codes = {
            row["number"]: row["bank_code"]
            for row in db.execute(
                "SELECT number, bank_code FROM network.accounts"
            ).fetchall()
        }
    graph, holdings = follow(reported, later, case["amount_paise"])
    return {
        **case,
        "victim_account": reported["from_account"],
        **describe(graph, holdings, reported["from_account"], bank_codes),
    }
