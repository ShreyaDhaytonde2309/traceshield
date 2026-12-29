import base64

from conftest import ACCOUNTS


def test_a_changed_receiver_is_blocked(customer):
    asha = customer("asha")
    intent = asha.intent(ACCOUNTS["ravi"], 10)
    signature = asha.sign(intent)
    intent["to_account"] = ACCOUNTS["kiran"]
    assert asha.authorize(intent, signature=signature).status_code == 403


def test_a_payment_cannot_be_sent_twice(customer):
    meera = customer("meera")
    intent = meera.intent(ACCOUNTS["ravi"], 10)
    assert meera.authorize(intent).status_code == 200
    assert meera.authorize(intent).status_code == 409


def test_settlement_without_a_guard_approval_is_refused(http, customer):
    asha = customer("asha")
    intent = asha.intent(ACCOUNTS["ravi"], 10)
    signature = asha.sign(intent)
    response = http.post(
        "/api/settlements",
        json={
            "intent": intent,
            "outcome": "allow",
            "valid_until": intent["expires_at"],
            "device_signature": signature,
            "guard_signature": signature,
        },
    )
    assert response.status_code == 403


def test_a_signature_from_another_key_is_refused(customer):
    asha, meera = customer("asha"), customer("meera")
    intent = asha.intent(ACCOUNTS["ravi"], 10)
    response = asha.authorize(intent, signature=meera.sign(intent))
    assert response.status_code == 403


def test_a_malformed_signature_is_rejected(customer):
    asha = customer("asha")
    intent = asha.intent(ACCOUNTS["ravi"], 10)
    signature = asha.sign(intent) + base64.b64encode(b"\x00").decode()
    assert asha.authorize(intent, signature=signature).status_code == 422


def test_the_pin_locks_after_five_wrong_attempts(env, customer):
    kiran = customer("kiran")
    intent = kiran.intent(ACCOUNTS["ravi"], 10)
    answers = [kiran.authorize(intent, pin="000000").json() for _ in range(6)]
    assert [answer["detail"] for answer in answers] == ["wrong PIN"] * 5 + [
        "PIN locked"
    ]
    assert kiran.authorize(intent, pin=env["DEMO_PIN"]).json()["detail"] == "PIN locked"
