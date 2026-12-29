import base64
import json
from pathlib import Path
from uuid import UUID

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from pydantic import BaseModel, ConfigDict, Field

PRIVATE_KEY_FILE = Path("/keys/private/guard.key")
PUBLIC_KEY_FILE = Path("/keys/public/guard.pub")
SIGNATURE_PATTERN = r"^[A-Za-z0-9+/]{86}==$"


class Intent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    payment_id: UUID
    from_account: str = Field(pattern=r"^[0-9]{12}$")
    to_account: str = Field(pattern=r"^[0-9]{12}$")
    amount_paise: int = Field(strict=True, gt=0, le=10**12)
    currency: str = Field(pattern=r"^INR$")
    nonce: str = Field(min_length=16, max_length=64)
    expires_at: int = Field(strict=True)
    device_id: UUID


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()


def device_message(intent):
    return canonical(intent.model_dump(mode="json"))


def approval_message(intent, valid_until, outcome):
    return canonical(
        {
            "intent": intent.model_dump(mode="json"),
            "outcome": outcome,
            "valid_until": valid_until,
        }
    )


def resolution_message(payment_id, action, valid_until):
    return canonical(
        {"payment_id": str(payment_id), "action": action, "valid_until": valid_until}
    )


def verify(public_key, signature, message):
    try:
        key = Ed25519PublicKey.from_public_bytes(base64.b64decode(public_key))
        key.verify(base64.b64decode(signature, validate=True), message)
    except (ValueError, InvalidSignature):
        return False
    return True


def guard_sign(message):
    key = Ed25519PrivateKey.from_private_bytes(PRIVATE_KEY_FILE.read_bytes())
    return base64.b64encode(key.sign(message)).decode()


def guard_public_key():
    return PUBLIC_KEY_FILE.read_text()
