import secrets
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
from conftest import WEB


def test_sign_in_is_limited_for_each_name(http):
    body = {"name": f"nobody{secrets.token_hex(4)}", "password": "wrong"}
    codes = [http.post("/api/bank/sessions", json=body).status_code for _ in range(6)]
    assert codes == [401] * 5 + [429]


def test_a_flood_of_requests_is_slowed(http):
    with (
        httpx.Client(base_url=WEB, timeout=30) as unpaced,
        ThreadPoolExecutor(20) as pool,
    ):
        replies = list(pool.map(lambda _: unpaced.get("/api/bank/health"), range(300)))
    time.sleep(3)
    refused = [reply for reply in replies if reply.status_code == 429]
    assert refused and refused[0].json()["detail"].startswith("too many requests")
    assert http.get("/api/bank/health").status_code == 200
