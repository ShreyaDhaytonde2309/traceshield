# API

| Service | Method and path | Purpose |
|---|---|---|
| bank | POST /sessions | Sign in |
| bank | GET /account | Own balance |
| bank | GET /payees | List payees |
| bank | GET /transfers | Own transfer history |
| bank | POST /devices | Register a device key |
| bank | POST /payees | Add a payee |
| bank | POST /intents | Create a payment intent |
| guard | POST /intents | Issue an intent, called by bank |
| guard | POST /authorizations | Submit a signed intent, with PIN when asked |
| guard | GET /reviews | List held payments, needs reviewer token |
| guard | POST /reviews/{intent_id} | Release or reject a held payment, needs reviewer token |
| network | GET /accounts/{number} | Account and balance |
| network | GET /accounts/{number}/transfers | Account history |
| network | POST /settlements | Settle an approved payment |
| network | POST /cases | Open a fraud case |
| network | GET /cases/{id}/trail | Get the money trail |
| network | POST /cases/{id}/review | Confirm or release tags |
| network | POST /cases/{id}/evidence | Build and anchor the report |

## Ledger contract

| Function | Purpose |
|---|---|
| publishAlert(accountHash) | Flag an account |
| withdrawAlert(accountHash) | Remove own flag |
| alertCount(accountHash) | Count banks that flagged it |
| anchorEvidence(caseId, fingerprint) | Store a report fingerprint |
