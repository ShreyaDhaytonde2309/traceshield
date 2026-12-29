import hashlib
import time

from common.auth import require_reviewer
from common.db import connect
from common.ledger import LEDGER_ERRORS, Registry
from common.signing import canonical
from fastapi import APIRouter, Depends, HTTPException
from fastapi.encoders import jsonable_encoder
from network.cases import find_transfer, get_trail
from psycopg.types.json import Jsonb
from pydantic import BaseModel

router = APIRouter(dependencies=[Depends(require_reviewer)])


class EvidenceFile(BaseModel):
    report: dict


def fingerprint_of(report):
    return hashlib.sha256(canonical(report)).digest()


@router.post("/cases/{case_id}/evidence", status_code=201)
def build_evidence(case_id: int):
    trail = get_trail(case_id)
    with connect() as db:
        reported = find_transfer(db, trail["transfer_id"])
        bank_code = db.execute(
            "SELECT bank_code FROM network.accounts WHERE number = %s",
            (reported["from_account"],),
        ).fetchone()["bank_code"]
    report = jsonable_encoder(
        {
            "trail": trail,
            "reported_transfer": reported,
            "reporting_bank": bank_code,
            "generated_at": int(time.time()),
        }
    )
    fingerprint = fingerprint_of(report)
    try:
        transaction = Registry().anchor(bank_code, case_id, fingerprint)
    except LEDGER_ERRORS:
        raise HTTPException(
            503, "shared ledger unavailable, nothing was anchored"
        ) from None
    with connect() as db:
        db.execute(
            "INSERT INTO network.evidence "
            "(case_id, report, fingerprint, anchored_tx) VALUES (%s, %s, %s, %s)",
            (case_id, Jsonb(report), fingerprint.hex(), transaction),
        )
    return {
        "fingerprint": fingerprint.hex(),
        "anchored_tx": transaction,
        "report": report,
    }


@router.post("/evidence/verify")
def verify_evidence(evidence: EvidenceFile):
    fingerprint = fingerprint_of(evidence.report)
    try:
        moment = Registry().anchored_at(fingerprint)
    except LEDGER_ERRORS:
        raise HTTPException(503, "shared ledger unavailable") from None
    return {
        "fingerprint": fingerprint.hex(),
        "anchored": moment > 0,
        "anchored_at": moment or None,
    }
