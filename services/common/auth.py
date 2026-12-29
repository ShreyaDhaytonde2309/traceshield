import hmac
import os
from typing import Annotated

from common.events import record_event
from fastapi import Header, HTTPException

SERVICE_HEADER = "x-service-token"


def matches(given, expected):
    return hmac.compare_digest(given.encode(), expected.encode())


def require_reviewer(authorization: Annotated[str, Header()] = ""):
    if not matches(authorization, "Bearer " + os.environ["REVIEW_TOKEN"]):
        record_event("reviewer_refused")
        raise HTTPException(401, "reviewer token required")


def require_service(x_service_token: Annotated[str, Header()] = ""):
    if not matches(x_service_token, os.environ["SERVICE_TOKEN"]):
        record_event("service_refused")
        raise HTTPException(401, "service token required")


def service_headers():
    return {SERVICE_HEADER: os.environ["SERVICE_TOKEN"]}
