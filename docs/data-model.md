# Data model

| Schema | Table | Main fields |
|---|---|---|
| bank | customers | id, name, password_hash, account_number |
| bank | sessions | token_hash, customer_id, expires_at |
| bank | devices | id, customer_id, public_key, registered_at |
| bank | payees | id, customer_id, account_number, added_at |
| guard | pins | account_number, pin_hash, panic_pin_hash, failed_attempts |
| guard | intents | id, payload, nonce, expires_at, status, device_signature |
| guard | decisions | intent_id, outcome, reason, score, reasons, signature, decided_at |
| network | accounts | number, bank_code, balance_paise |
| network | transfers | id, from_account, to_account, amount_paise, settled_at, status |
| network | cases | id, transfer_id, amount_paise, status, opened_at |
| network | tags | case_id, account_number, amount_paise, expires_at, status, released_at |
| network | evidence | case_id, report, fingerprint, anchored_tx, created_at |

Money is stored as integer paise. PINs and passwords are stored as salted hashes.
