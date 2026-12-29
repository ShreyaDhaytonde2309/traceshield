import hmac
import os
from typing import Annotated

from fastapi import Header, HTTPException


def require_reviewer(authorization: Annotated[str, Header()] = ""):
    expected = "Bearer " + os.environ["REVIEW_TOKEN"]
    if not hmac.compare_digest(authorization.encode(), expected.encode()):
        raise HTTPException(401, "reviewer token required")
