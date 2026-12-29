# Architecture

## Components

| Component | Responsibility | Technology |
|---|---|---|
| web | Customer screens and investigator dashboard | React |
| bank | Login, customers, payees, devices | FastAPI |
| guard | Signature check, risk score, PIN check, approval | FastAPI, scikit-learn |
| network | Balances, settlement, money trail, holds | FastAPI, NetworkX |
| ledger | Shared alerts and evidence fingerprints | Solidity, Hardhat |
| database | One server, one schema per service | PostgreSQL |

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
2. The customer device signs the intent.
3. The customer enters a PIN.
4. The guard verifies the signature, expiry and PIN, then scores the risk.
5. The guard allows, asks for more verification, holds or blocks.
6. For an allowed payment the guard signs the decision.
7. The network settles only if both the device and guard signatures match the payment.

The network is the enforcement point. A compromised bank service cannot skip the guard, because it does not hold the guard key or the device key.

## Signed fields

`payment_id`, `from_account`, `to_account`, `amount_paise`, `currency`, `nonce`, `expires_at`, `device_id`

Fields are serialized with sorted keys and no spaces, then signed with Ed25519. Amounts and expiry times are integers. Keys and signatures travel as base64. The guard key pair is generated at first start and kept in container volumes.

## Risk policy

| Score | Decision |
|---|---|
| 0 to 30 | Allow |
| 31 to 70 | Verify again |
| 71 to 100 | Hold for review |

A failed signature, expired intent or reused one-time value blocks the payment whatever the score is. Thresholds are demonstration values.

## Sticky money

When a case opens, the reported amount is tagged.

- Money that already moved is followed in time order. Each later outflow carries the tag first, up to the tagged amount in that account.
- A tagged amount cannot leave the account until review.
- The rest of the balance works normally.
- Splits divide the tag between receivers.
- A tag expires after a set time unless an investigator confirms it.
- The total of held tags and money already cashed out always equals the reported amount.

## Shared alerts

The ledger stores a keyed hash of the flagged account, the reporting bank and the time. The key is shared by member banks and never stored on the ledger. Only registered banks can write. No personal data is stored.
