import os

import httpx
from common.auth import service_headers
from fastapi import HTTPException

TIMEOUT_SECONDS = 10


def call_service(variable, method, path, **options):
    try:
        response = httpx.request(
            method,
            os.environ[variable] + path,
            headers=service_headers(),
            timeout=TIMEOUT_SECONDS,
            **options,
        )
        body = response.json()
    except (httpx.HTTPError, ValueError):
        raise HTTPException(503, "service unavailable") from None
    if response.status_code >= 500:
        raise HTTPException(503, "service unavailable")
    if response.is_error:
        raise HTTPException(response.status_code, body.get("detail", "request failed"))
    return body
