import pytest

INJECTIONS = ["' OR '1'='1", "asha'--", "asha; DROP TABLE bank.customers", "asha\x00"]


def send_raw(http, path, content):
    headers = {"content-type": "application/json"}
    return http.post(path, content=content, headers=headers)


@pytest.mark.parametrize("name", INJECTIONS)
def test_injection_in_the_name_is_rejected(http, name):
    body = {"name": name, "password": "anything"}
    assert http.post("/api/bank/sessions", json=body).status_code == 422


def test_injection_in_the_password_does_not_sign_in(http):
    body = {"name": "meera", "password": "' OR 1=1 --"}
    assert http.post("/api/bank/sessions", json=body).status_code == 401


@pytest.mark.parametrize(
    "number", ["1 OR 1=1", "100000000002' --", "../health", "١" * 12]
)
def test_account_numbers_accept_only_twelve_digits(customer, number):
    asha = customer("asha")
    response = asha.post("/api/bank/payees", {"account_number": number})
    assert response.status_code == 422


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity"])
def test_non_finite_numbers_do_not_crash(http, value):
    intent = f'{{"amount_paise":{value}}}'
    content = f'{{"intent":{intent},"signature":"x","pin":"1"}}'
    assert send_raw(http, "/api/authorizations", content).status_code == 422


def test_validation_errors_do_not_echo_what_was_sent(http):
    body = {"name": "asha", "password": "do-not-repeat" * 20}
    response = http.post("/api/bank/sessions", json=body)
    assert response.status_code == 422
    assert "do-not-repeat" not in response.text


def test_oversized_bodies_are_refused(http):
    content = f'{{"name":"asha","password":"{"a" * 200_000}"}}'
    assert send_raw(http, "/api/bank/sessions", content).status_code == 413


def test_deeply_nested_bodies_do_not_crash(http, reviewer):
    nested = "[" * 20_000 + "]" * 20_000
    content = f'{{"report":{{"a":{nested}}}}}'
    headers = {"content-type": "application/json", **reviewer}
    response = http.post("/api/evidence/verify", content=content, headers=headers)
    assert response.status_code in (200, 400, 413, 422)
