import os

import httpx
from common.db import connect
from common.signing import approval_message, guard_sign
from fastapi import HTTPException
from guard.store import set_status


def approve(intent, valid_until):
    return guard_sign(approval_message(intent, valid_until))


def settle(intent, device_signature, approval, valid_until):
    try:
        response = httpx.post(
            os.environ["NETWORK_URL"] + "/settlements",
            json={
                "intent": intent.model_dump(mode="json"),
                "valid_until": valid_until,
                "device_signature": device_signature,
                "guard_signature": approval,
            },
            timeout=10,
        )
    except httpx.HTTPError:
        raise HTTPException(503, "payment network unavailable")
    if response.is_error:
        raise HTTPException(response.status_code, response.json()["detail"])
    with connect() as db:
        set_status(db, intent.payment_id, "settled")
    return response.json()
