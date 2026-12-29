import hashlib
import logging

log = logging.getLogger("uvicorn.error")


def record_event(event, **details):
    fields = " ".join(f"{key}={str(value)!r}" for key, value in details.items())
    log.warning("security_event=%s %s", event, fields)


def reference(value):
    return hashlib.sha256(value.encode()).hexdigest()[:12]
