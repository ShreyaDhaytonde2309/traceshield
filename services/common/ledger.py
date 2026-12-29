import hashlib
import hmac
import json
import os
from pathlib import Path

from web3 import Web3
from web3.exceptions import Web3Exception

LEDGER_ERRORS = (OSError, Web3Exception)


def ledger_dir():
    return Path(os.environ["LEDGER_DIR"])


def web3_client():
    provider = Web3.HTTPProvider(
        os.environ["LEDGER_URL"],
        request_kwargs={"timeout": 5},
        exception_retry_configuration=None,
    )
    return Web3(provider)


def account_hash(account_number):
    key = os.environ["ALERT_KEY"].encode()
    return hmac.new(key, account_number.encode(), hashlib.sha256).digest()


class Registry:
    def __init__(self):
        info = json.loads((ledger_dir() / "registry.json").read_text())
        self.w3 = web3_client()
        if not self.w3.eth.get_code(info["address"]):
            raise Web3Exception("registry contract is not deployed")
        self.contract = self.w3.eth.contract(address=info["address"], abi=info["abi"])
        self.banks = info["banks"]

    def alert_count(self, account_number):
        hashed = account_hash(account_number)
        return self.contract.functions.alertCount(hashed).call()

    def set_alert(self, bank_code, account_number, wanted):
        hashed = account_hash(account_number)
        bank = self.banks[bank_code]
        if self.contract.functions.flagged(hashed, bank).call() == wanted:
            return
        change = "publishAlert" if wanted else "withdrawAlert"
        self.send(bank_code, self.contract.functions[change](hashed))

    def anchor(self, bank_code, case_id, fingerprint):
        call = self.contract.functions.anchorEvidence(case_id, fingerprint)
        return self.send(bank_code, call)

    def anchored_at(self, fingerprint):
        return self.contract.functions.anchoredAt(fingerprint).call()

    def send(self, bank_code, call):
        sent = call.transact({"from": self.banks[bank_code]})
        receipt = self.w3.eth.wait_for_transaction_receipt(sent, timeout=10)
        if receipt["status"] != 1:
            raise Web3Exception("transaction failed")
        return sent.to_0x_hex()
