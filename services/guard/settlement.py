import os
import time

import httpx
from common.db import connect
from common.signing import approval_message, guard_sign, resolution_message
from common.transfers import public_view
from fastapi import HTTPException
from guard.store import set_status

APPROVAL_LIFETIME_SECONDS = 120


def approve(intent, valid_until, outcome):
    return guard_sign(approval_message(intent, valid_until, outcome))


def post_to_network(path, payload):
    try:
        response = httpx.post(
            os.environ["NETWORK_URL"] + path, json=payload, timeout=10
        )
    except httpx.HTTPError:
        raise HTTPException(503, "payment network unavailable")
    if response.is_error:
        raise HTTPException(response.status_code, response.json()["detail"])
    return response.json()


def settle(intent, device_signature, approval, valid_until, outcome):
    transfer = post_to_network(
        "/settlements",
        {
            "intent": intent.model_dump(mode="json"),
            "outcome": outcome,
            "valid_until": valid_until,
            "device_signature": device_signature,
            "guard_signature": approval,
        },
    )
    status = "panic_held" if transfer["status"] == "held" else "settled"
    with connect() as db:
        set_status(db, intent.payment_id, status)
    return public_view(transfer)


def resolve(payment_id, action):
    valid_until = int(time.time()) + APPROVAL_LIFETIME_SECONDS
    signature = guard_sign(resolution_message(payment_id, action, valid_until))
    transfer = post_to_network(
        f"/transfers/{payment_id}/resolve",
        {"action": action, "valid_until": valid_until, "guard_signature": signature},
    )
    return public_view(transfer)
