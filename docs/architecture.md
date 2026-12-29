# Architecture

## Components

| Component | Responsibility | Technology |
|---|---|---|
| web | Customer screens and investigator dashboard | React |
| bank | Login, customers, payees, devices | FastAPI |
| guard | Signature check, risk score, PIN check, approval | FastAPI, scikit-learn |
| network | Balances, settlement, money trail, holds, evidence | FastAPI, NetworkX |
| ledger | Shared alerts and evidence fingerprints | Solidity, Hardhat |
| database | One server, one schema and one login per service | PostgreSQL |

## Diagram

```mermaid
flowchart LR
    web --> bank
    bank --> guard
    guard --> network
    guard --> ledger
    network --> ledger
```

## Payment flow

1. The bank asks the guard for a payment intent with a one-time value and an expiry time.
2. The customer checks the details and enters a PIN, and the device signs the intent.
3. The guard checks that the details are unchanged, unexpired and correctly signed, and checks the PIN.
4. The guard scores the risk.
5. With the normal PIN, a low score is allowed, a medium score asks the customer to confirm after a warning, and a high score is held for a reviewer. With the panic PIN, the guard orders a silent hold.
6. The guard signs an approval or a hold order with a time limit.
7. The network acts only if both the device and guard signatures match the payment and the order has not expired.

The network is the enforcement point. A compromised bank service cannot skip the guard, because it does not hold the guard key or the device key.

Each service signs in to the database with its own login and password. The bank login cannot reach the guard or network schemas, so a compromised bank service cannot read PIN hashes, edit balances or mark a payment as approved.

## Signed fields

`payment_id`, `from_account`, `to_account`, `amount_paise`, `currency`, `nonce`, `expires_at`, `device_id`

Fields are serialized with sorted keys and no spaces, then signed with Ed25519. Amounts and expiry times are integers. Keys and signatures travel as base64. The guard key pair is generated at first start and kept in container volumes.

## Customer screen

The browser creates the device key pair. The private key cannot be exported and stays in browser storage. The screen shows the sender, receiver and amount from the intent, and signs only after the customer confirms. The web server passes bank requests to the bank and only the authorization request to the guard, so the PIN does not pass through the bank service.

## Investigator screen and attack lab

The investigator tab needs the reviewer token. It lists held payments and recent transfers, opens cases, draws the money trail, confirms or releases holds and builds evidence files. The attack lab tab sends real attack requests with demo accounts and shows what the server answered. The web server relays only the reviewer, case, verification and settlement paths that these tabs need.

## Panic hold

The network takes the money out of the sender account and gives it to nobody. The sender sees the same success message, balance and history as for a normal payment. The receiver sees nothing. The payment appears first in the reviewer list, and a reviewer releases it to the receiver or returns it to the sender. Held payments do not count as payment history for the risk score.

## Risk policy

| Score | Decision |
|---|---|
| 0 to 30 | Allow |
| 31 to 70 | Warn and ask the customer to confirm |
| 71 to 100 | Hold for review |

| Signal | Points |
|---|---|
| Device has no earlier settled payment | 25 |
| Receiver never paid before | 20 |
| Receiver reported for fraud, for each reporting bank | 45 |
| Amount 5 times the usual or more | 25 |
| Amount 3 to 5 times the usual | 15 |
| 3 or more approvals in 10 minutes | 25 |
| Isolation Forest finds an unusual pattern | 15 |

The score is capped at 100. The model is trained at start on synthetic data. A failed signature, expired intent or reused one-time value blocks the payment whatever the score is. Thresholds and points are demonstration values.

## Money trail

An investigator opens a case for one settled transfer and an amount. The network follows later settled transfers in time order. Each outflow carries the reported money first, up to what the account still holds of it. The result lists where the money is now, sorted by amount, how much left as cash, how much came back to the victim and each hop. Transfers to account `000000000000` stand for cash withdrawals.

## Sticky money

When a case opens, the reported amount is tagged.

- Money that already moved is followed in time order. Each later outflow carries the tag first, up to the tagged amount in that account.
- A tagged amount cannot leave the account until review.
- The rest of the balance works normally.
- Splits divide the tag between receivers.
- A tag expires after a set time unless an investigator confirms it.
- The total of held tags and money already cashed out always equals the reported amount.

Tags are placed when the case opens. A tag lasts 24 hours unless a reviewer confirms it, and a reviewer can release it for one account or for all. The account owner sees how much is held and how much is free. Opening or reviewing a case blocks settlement for that moment, so money cannot slip out while tags are placed.

## Shared alerts

The ledger stores a keyed hash of the flagged account, the reporting bank and the time. The key is shared by member banks and never stored on the ledger. Only registered banks can write. No personal data is stored.

An alert is published when a reviewer confirms a tag, and the bank that holds the victim account is the reporting bank. Releasing the tag withdraws the alert, unless the same bank still confirms that account in another case. The guard reads the alert count straight from the ledger before each payment. One report is enough to ask the payer to confirm, and two are enough to hold the payment. The payer is told how many banks reported the account.

## Evidence file

A reviewer builds a report of a case with the reported transfer, the trail and the tags. The report stays in the bank database, and only its SHA-256 fingerprint goes on the ledger. A report file can be checked later, and any change to it makes the check fail.
