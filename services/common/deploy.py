import json

from common.ledger import ledger_dir, web3_client

BANK_CODES = ("BANK-A", "BANK-B")


def main():
    w3 = web3_client()
    artifact = json.loads((ledger_dir() / "AlertRegistry.json").read_text())
    registry = ledger_dir() / "registry.json"
    deployed = json.loads(registry.read_text()) if registry.exists() else None
    if deployed and w3.eth.get_code(deployed["address"]):
        return
    admin, *others = w3.eth.accounts
    banks = dict(zip(BANK_CODES, others, strict=False))
    contract = w3.eth.contract(abi=artifact["abi"], bytecode=artifact["bytecode"])
    sent = contract.constructor(list(banks.values())).transact({"from": admin})
    address = w3.eth.wait_for_transaction_receipt(sent)["contractAddress"]
    details = {"address": address, "abi": artifact["abi"], "banks": banks}
    registry.write_text(json.dumps(details))


if __name__ == "__main__":
    main()
