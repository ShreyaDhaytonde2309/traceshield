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

Money is stored as integer paise. PINs and passwords are stored as Argon2id hashes. Indexes cover account history, device and sender lookups, held amounts and session expiry.

| Record | Status values |
|---|---|
| Transfer | settled, held, reversed |
| Case | open, confirmed, closed |
| Tag | held, confirmed, released |

A held tag past its expiry is shown as expired and no longer holds money.

## Database logins

| Login | Own tables | Reads from other schemas |
|---|---|---|
| bank_service | Reads and adds bank customers, sessions, payees and devices; deletes sessions | Nothing |
| guard_service | Reads, adds and updates intents and PINs; reads and adds decisions | Customer account numbers and device public keys |
| network_service | Reads and updates accounts; reads, adds and updates transfers, cases and tags; adds evidence | Customer account numbers and device public keys |

The only rows a service login can delete are sessions. Decisions can only be added, not changed.
