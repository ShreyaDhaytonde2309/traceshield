# Architecture

## Components

| Component | Responsibility | Technology |
|---|---|---|
| web | Overview, customer screens, investigator screen and attack lab | React, nginx |
| bank | Sign in, customers, payees, devices | FastAPI |
| guard | Signature check, PIN check, risk score, approval | FastAPI, scikit-learn |
| network | Balances, settlement, money trail, holds, evidence | FastAPI, NetworkX |
| ledger | Fraud alerts and evidence fingerprints | Solidity, Hardhat |
| database | One server, one schema and one login per service | PostgreSQL |

## System

```mermaid
flowchart LR
    browser[Browser] --> web
    web --> bank
    web --> guard
    web --> network
    bank --> guard
    bank --> network
    guard --> network
    guard --> ledger
    network --> ledger
    bank --> db[(Database)]
    guard --> db
    network --> db
```

Only the web server is published, and only on the local machine. It serves the built app and forwards exact API paths after resolving the address, so a crafted path cannot reach anything else. It also sets security headers and limits the size and rate of requests.

## Trust boundaries

| Boundary | What is checked |
|---|---|
| Browser to web server | Exact paths, request size and rate |
| Web server to services | Session token, reviewer token or payment signatures |
| Internal endpoints | Service token held by the bank and guard |
| Guard to network | Device and guard signatures |
| Service to database | Own login with only the rights it needs |

The containers use three networks. The web server reaches only the services. The database and ledger networks have no route to the internet.

Two one-time containers run first: `keys` creates the guard key pair and `contract` deploys the alert registry. Each service and the web server report their health, and the web server starts after the services are healthy.

## Payment flow

```mermaid
sequenceDiagram
    participant C as Customer device
    participant B as Bank
    participant G as Guard
    participant N as Network
    C->>B: Receiver and amount
    B->>G: Request an intent
    G-->>B: Intent with one-time value and expiry
    B-->>C: Intent to check and sign
    C->>G: Signed intent and PIN
    G->>G: Verify and score the risk
    G->>N: Signed approval or hold order
    N->>N: Check both signatures
    N-->>G: Result
    G-->>C: Sent, warned or held
```

1. The guard checks that the details are unchanged, unexpired and correctly signed, then checks the PIN.
2. With the normal PIN, a low score is allowed, a medium score asks the customer to confirm after a warning, and a high score is held for a reviewer. If the shared ledger cannot be reached, the customer is asked to confirm.
3. With the panic PIN, the guard orders a silent hold.
4. The network settles or holds a payment only if both signatures match it and the order has not expired. Releasing or returning a held payment needs a new order signed by the guard.

The network is the enforcement point. A compromised bank service cannot skip the guard, because it does not hold the guard key or the device key.

## Signed fields

`payment_id`, `from_account`, `to_account`, `amount_paise`, `currency`, `nonce`, `expires_at`, `device_id`

Fields are serialized with sorted keys and no spaces, then signed with Ed25519. Amounts and expiry times are integers. Keys and signatures travel as base64. The guard key pair is generated at first start and kept in container volumes.

## Customer screen

The browser creates the device key pair. The private key cannot be exported and stays in browser storage. The screen shows the sender, receiver and amount from the intent, and signs only after the customer confirms. The PIN goes to the guard and does not pass through the bank service.

## Sign in and PIN limits

Passwords and PINs are stored as Argon2id hashes. A PIN locks after 5 wrong attempts. The count is saved on its own, so a request that fails later cannot undo it. The bank accepts 5 sign in attempts a minute for each name. Sessions last 30 minutes, and signing out deletes them.

## Investigator screen and attack lab

The investigator screen needs the reviewer token. Its review queue lists held payments and recent transfers. The case view draws the money trail, confirms or releases holds and builds evidence files. The attack lab sends real attack requests with demo accounts and shows what the server answered.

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
| Shared alerts could not be checked | 35 |

The score is capped at 100. The model is trained at start on synthetic data. A failed signature, expired intent or reused one-time value blocks the payment whatever the score is. Thresholds and points are demonstration values.

## Panic hold

The network takes the money out of the sender account and gives it to nobody. The sender sees the same success message, balance and history as for a normal payment. The receiver sees nothing. The payment appears first in the review queue, and a reviewer releases it to the receiver or returns it to the sender. Held payments do not count as payment history for the risk score. If the sender does not have the money, nothing is reserved and the alert stays in the queue, also when the same payment is sent again with changes.

## Fraud case

```mermaid
flowchart LR
    report[Report a transfer] --> trace[Follow later transfers]
    trace --> hold[Hold traced amounts]
    hold -->|confirm| alert[Publish alert]
    hold -->|release or expiry| free[Money is free]
    trace --> file[Anchor evidence file]
```

## Money trail

An investigator opens a case for one settled transfer and an amount. The network follows later settled transfers in time order. Each outflow carries the reported money first, up to what the account still holds of it. The result lists where the money is now, how much left as cash, how much came back to the victim and each hop. Money that comes back to the victim stays there and is not followed further. Transfers to account `000000000000` stand for cash withdrawals.

## Sticky money

- Tags are placed on the traced amounts when the case opens.
- A tagged amount cannot leave the account until review. The rest of the balance works normally.
- Splits divide the tag between receivers.
- A tag lasts 24 hours unless a reviewer confirms it, and a reviewer can release it for one account or for all.
- The account owner sees how much is held and how much is free.
- Opening or reviewing a case blocks settlement for that moment, so money cannot slip out while tags are placed.

## Shared alerts

The ledger stores a keyed hash of the flagged account, the reporting bank and the time. The key is shared by member banks and never stored on the ledger. Only registered banks can write.

An alert is published when a reviewer confirms a tag, and the bank that holds the victim account is the reporting bank. Releasing the tag withdraws the alert, unless the same bank still confirms that account in another case. The guard reads the alert count straight from the ledger before each payment. One report is enough to ask the payer to confirm, and two are enough to hold the payment. The payer is told how many banks reported the account.

## Evidence file

A reviewer builds a report of a case with the reported transfer, the trail and the tags. The report stays in the network tables of the database, and only its SHA-256 fingerprint goes on the ledger. A report file can be checked later, and any change to it makes the check fail.

## Database logins

Each service signs in to the database with its own login and password. The bank login cannot reach the guard or network schemas, so a compromised bank service cannot read PIN hashes, edit balances or mark a payment as approved. See [data model](data-model.md).
