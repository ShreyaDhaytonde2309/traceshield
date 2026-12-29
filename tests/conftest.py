import base64
import json
import os
import time
from http.client import HTTPConnection
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parent.parent
WEB = os.environ.get("WEB_URL", "http://127.0.0.1:5173")
ACCOUNTS = {
    "asha": "100000000001",
    "ravi": "100000000002",
    "sunil": "100000000003",
    "meera": "200000000001",
    "vikram": "200000000002",
    "kiran": "200000000003",
    "dev": "200000000004",
}


def load_env():
    source = ROOT / ".env"
    if not source.exists():
        source = ROOT / ".env.example"
    pairs = (line.partition("=") for line in source.read_text().splitlines())
    return {name: value for name, separator, value in pairs if separator}


def encode(raw):
    return base64.b64encode(raw).decode()


class Customer:
    def __init__(self, http, env, name):
        self.http = http
        self.env = env
        self.account = ACCOUNTS[name]
        response = http.post(
            "/api/bank/sessions",
            json={"name": name, "password": env["DEMO_PASSWORD"]},
        )
        assert response.status_code == 201, response.text
        self.headers = {"authorization": f"Bearer {response.json()['token']}"}
        self.key = Ed25519PrivateKey.generate()
        public = encode(self.key.public_key().public_bytes_raw())
        response = self.post("/api/bank/devices", {"public_key": public})
        assert response.status_code == 201, response.text
        self.device = response.json()["id"]

    def get(self, path):
        return self.http.get(path, headers=self.headers)

    def post(self, path, body):
        return self.http.post(path, json=body, headers=self.headers)

    def intent(self, to_account, rupees):
        response = self.post("/api/bank/payees", {"account_number": to_account})
        assert response.status_code == 201, response.text
        response = self.post(
            "/api/bank/intents",
            {
                "to_account": to_account,
                "amount_paise": rupees * 100,
                "device_id": self.device,
            },
        )
        assert response.status_code == 201, response.text
        return response.json()

    def sign(self, intent):
        message = json.dumps(intent, sort_keys=True, separators=(",", ":"))
        return encode(self.key.sign(message.encode()))

    def authorize(self, intent, pin=None, confirmed=True, signature=None):
        return self.http.post(
            "/api/authorizations",
            json={
                "intent": intent,
                "signature": signature or self.sign(intent),
                "pin": pin or self.env["DEMO_PIN"],
                "confirmed": confirmed,
            },
        )


@pytest.fixture(scope="session")
def env():
    return load_env()


def pace(request):
    time.sleep(0.06)


@pytest.fixture(scope="session")
def http():
    hooks = {"request": [pace]}
    with httpx.Client(base_url=WEB, timeout=30, event_hooks=hooks) as client:
        yield client


@pytest.fixture(scope="session")
def reviewer(env):
    return {"authorization": f"Bearer {env['REVIEW_TOKEN']}"}


@pytest.fixture
def customer(http, env):
    return lambda name: Customer(http, env, name)


@pytest.fixture
def raw_get():
    def send(path):
        target = urlsplit(WEB)
        connection = HTTPConnection(target.hostname, target.port, timeout=30)
        connection.request("GET", path)
        response = connection.getresponse()
        body = response.read().decode(errors="replace")
        connection.close()
        return response.status, body

    return send
