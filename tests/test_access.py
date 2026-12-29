import pytest
from conftest import ACCOUNTS

PAYMENT = "00000000-0000-4000-8000-0000000000ff"
PROTECTED = [
    ("GET", "/api/bank/account"),
    ("GET", "/api/bank/payees"),
    ("GET", "/api/bank/transfers"),
    ("POST", "/api/bank/payees"),
    ("POST", "/api/bank/devices"),
    ("POST", "/api/bank/intents"),
    ("DELETE", "/api/bank/sessions"),
    ("GET", "/api/reviews"),
    ("POST", f"/api/reviews/{PAYMENT}"),
    ("GET", "/api/cases"),
    ("GET", "/api/cases/reportable"),
    ("GET", "/api/cases/1/trail"),
    ("POST", "/api/cases"),
    ("POST", "/api/cases/1/review"),
    ("POST", "/api/cases/1/alerts"),
    ("POST", "/api/cases/1/evidence"),
    ("POST", "/api/evidence/verify"),
]
INTERNAL = [
    "/api/cases/../accounts/100000000001",
    "/api/cases/%2e%2e/accounts/100000000001",
    "/api/cases%2f..%2faccounts/100000000001",
    "/api/settlements/../accounts/100000000001/transfers",
    "/api/reviews/../openapi.json",
    "/api/bank/docs",
    "/api/bank/redoc",
    "/api/bank/openapi.json",
]


@pytest.mark.parametrize(("method", "path"), PROTECTED)
def test_protected_endpoints_refuse_anonymous_callers(http, method, path):
    assert http.request(method, path, json={}).status_code == 401


@pytest.mark.parametrize(("method", "path"), PROTECTED)
def test_protected_endpoints_refuse_a_wrong_token(http, method, path):
    headers = {"authorization": "Bearer not-a-real-token"}
    assert http.request(method, path, json={}, headers=headers).status_code == 401


@pytest.mark.parametrize("path", INTERNAL)
def test_internal_paths_are_not_reachable(raw_get, path):
    status, body = raw_get(path)
    assert status in (404, 405)
    for secret in ("balance_paise", "from_account", "openapi", "swagger"):
        assert secret not in body


def test_payer_account_comes_from_the_session(customer):
    asha = customer("asha")
    asha.post("/api/bank/payees", {"account_number": ACCOUNTS["ravi"]})
    response = asha.post(
        "/api/bank/intents",
        {
            "from_account": ACCOUNTS["kiran"],
            "to_account": ACCOUNTS["ravi"],
            "amount_paise": 100,
            "device_id": asha.device,
        },
    )
    assert response.json()["from_account"] == asha.account


def test_another_customers_device_is_refused(customer):
    asha, meera = customer("asha"), customer("meera")
    meera.post("/api/bank/payees", {"account_number": ACCOUNTS["ravi"]})
    response = meera.post(
        "/api/bank/intents",
        {
            "to_account": ACCOUNTS["ravi"],
            "amount_paise": 100,
            "device_id": asha.device,
        },
    )
    assert response.status_code == 422


def test_signing_out_ends_the_session(customer):
    asha = customer("asha")
    assert asha.get("/api/bank/account").status_code == 200
    response = asha.http.delete("/api/bank/sessions", headers=asha.headers)
    assert response.status_code == 204
    assert asha.get("/api/bank/account").status_code == 401
