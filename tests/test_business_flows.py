import pytest
from conftest import ACCOUNTS

STOLEN_TRANSFER = "00000000-0000-4000-8000-000000000001"


@pytest.fixture(scope="module")
def results():
    return {}


def review(http, reviewer, payment, action):
    return http.post(
        f"/api/reviews/{payment}", json={"action": action}, headers=reviewer
    ).status_code


def test_payments_and_reviews(http, env, reviewer, customer):
    asha = customer("asha")
    for path in ("account", "payees", "transfers"):
        assert asha.get(f"/api/bank/{path}").status_code == 200

    normal = asha.intent(ACCOUNTS["ravi"], 500)
    assert asha.authorize(normal).status_code == 200
    wrong = asha.intent(ACCOUNTS["ravi"], 100)
    assert asha.authorize(wrong, pin="000000").status_code == 403

    panic = [asha.intent(ACCOUNTS["ravi"], 1000) for _ in range(2)]
    for intent in panic:
        response = asha.authorize(intent, pin=env["DEMO_PANIC_PIN"])
        assert response.status_code == 200
        assert "status" not in response.json()

    held = [asha.intent(ACCOUNTS[name], 25000) for name in ("vikram", "kiran")]
    for intent in held:
        assert asha.authorize(intent).status_code == 202

    assert http.get("/api/reviews", headers=reviewer).status_code == 200
    assert review(http, reviewer, held[0]["payment_id"], "release") == 200
    assert review(http, reviewer, held[1]["payment_id"], "reject") == 200
    assert review(http, reviewer, panic[0]["payment_id"], "release") == 200
    assert review(http, reviewer, panic[1]["payment_id"], "reject") == 200


def test_cases_alerts_and_evidence(http, env, reviewer, customer):
    def post(path, body=None):
        return http.post(path, json=body, headers=reviewer)

    assert post("/api/cases", {"transfer_id": STOLEN_TRANSFER}).status_code == 201
    for path in ("/api/cases", "/api/cases/reportable", "/api/cases/1/trail"):
        assert http.get(path, headers=reviewer).status_code == 200

    confirm = {"action": "confirm", "account_number": ACCOUNTS["dev"]}
    response = post("/api/cases/1/review", confirm)
    assert response.status_code == 200
    assert response.json()["flagged_accounts"] == [ACCOUNTS["dev"]]
    release = {"action": "release", "account_number": ACCOUNTS["ravi"]}
    assert post("/api/cases/1/review", release).status_code == 200
    assert post("/api/cases/1/alerts").status_code == 200

    made = post("/api/cases/1/evidence")
    assert made.status_code == 201
    report = made.json()["report"]
    assert post("/api/evidence/verify", {"report": report}).json()["anchored"]
    report["trail"]["cashed_out_paise"] += 100
    assert not post("/api/evidence/verify", {"report": report}).json()["anchored"]

    meera = customer("meera")
    warned = meera.authorize(meera.intent(ACCOUNTS["dev"], 500), confirmed=False)
    assert warned.status_code == 202
    assert warned.json()["reported_by_banks"] == 1

    vikram = customer("vikram")
    intent = vikram.intent(ACCOUNTS["asha"], 100)
    assert vikram.authorize(intent, pin=env["DEMO_PANIC_PIN"]).status_code == 200
    assert review(http, reviewer, intent["payment_id"], "release") == 409
