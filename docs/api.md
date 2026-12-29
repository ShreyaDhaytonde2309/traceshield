# API

Only the web app is published, on port 5173. The browser reaches the bank under `/api/bank/`, the guard under `/api/authorizations` and `/api/reviews`, and the network under `/api/cases`, `/api/evidence/verify` and `/api/settlements`. All other endpoints are reachable only between the services, and those marked internal need the `x-service-token` header. Every service also answers `GET /health`. Interactive API documents are turned off.

| Service | Method and path | Purpose |
|---|---|---|
| bank | POST /sessions | Sign in, 5 attempts a minute for each name |
| bank | DELETE /sessions | Sign out |
| bank | GET /account | Own balance |
| bank | GET /payees | List payees |
| bank | GET /transfers | Own transfer history |
| bank | POST /devices | Register a device key |
| bank | POST /payees | Add a payee |
| bank | POST /intents | Create a payment intent |
| guard | POST /intents | Issue an intent, internal |
| guard | POST /authorizations | Submit a signed intent with the PIN |
| guard | GET /reviews | List held payments, needs reviewer token |
| guard | POST /reviews/{intent_id} | Release or reject a held payment, needs reviewer token |
| network | GET /accounts/{number} | Account and balance, internal |
| network | GET /accounts/{number}/transfers | Account history, internal |
| network | POST /settlements | Settle or hold a payment approved by the guard |
| network | POST /transfers/{id}/resolve | Release or return a held payment |
| network | GET /cases | List cases, needs reviewer token |
| network | GET /cases/reportable | List recent transfers without a case, needs reviewer token |
| network | POST /cases | Open a fraud case, needs reviewer token |
| network | GET /cases/{id}/trail | Get the money trail, needs reviewer token |
| network | POST /cases/{id}/review | Confirm or release tags, needs reviewer token |
| network | POST /cases/{id}/alerts | Publish the case alerts again, needs reviewer token |
| network | POST /cases/{id}/evidence | Build and anchor the report, needs reviewer token |
| network | POST /evidence/verify | Check a report file against the ledger, needs reviewer token |

## Payment authorization answers

| Status | Meaning |
|---|---|
| 200 | Settled. A panic payment gets the same answer |
| 202 | Needs confirmation or held for review, with the number of banks that reported the receiver |
| 403 | Refused, for example changed details or a wrong PIN |
| 404 | Unknown payment |
| 409 | Already processed, not enough money, or part of the balance held for review |
| 413 | Request is too large |
| 422 | Badly formed request. The answer does not repeat what was sent |
| 429 | Too many requests |
| 503 | A service is unavailable |

## Ledger contract

| Function | Purpose |
|---|---|
| publishAlert(accountHash) | Flag an account |
| withdrawAlert(accountHash) | Remove own flag |
| alertCount(accountHash) | Count banks that flagged it |
| anchorEvidence(caseId, fingerprint) | Store a report fingerprint |
| flagged(accountHash, bank) | Check one bank's flag |
| anchoredAt(fingerprint) | Read when a fingerprint was stored |
