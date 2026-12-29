# Demo

## Before you start

1. Run `docker compose down -v`, then `docker compose up --build`.
2. Open http://localhost:5173.
3. Keep `.env` at hand for the demo password, the two PINs and the reviewer token.
4. Reset again before every rehearsal, because attacks change balances and reports.

## Script

### 1. Overview

Explain the problem and the four stages: sign, check, enforce, recover.

### 2. Attack lab

Enter the password, PIN and panic PIN, then run these in order.

| Button | What to point at |
|---|---|
| Change the receiver after signing | The server refuses the altered payment |
| Send the same signed payment twice | The second request is refused |
| Skip the guard and call the bank network | No guard approval, no money |
| Stolen password and PIN | Right credentials, still held |
| Forced to pay, panic PIN | Payer sees success, receiver gets nothing |
| Victim is talked into paying a scammer | A warning is not always enough, so recovery matters |

### 3. Investigator

1. In the review queue, return the panic payment to the sender and reject the stolen one.
2. Open a case on the 80,000 rupee transfer from `100000000003`. The database starts with this theft.
3. Follow the money trail: several accounts, two banks, part withdrawn as cash.
4. Confirm the hold on `200000000004`. This publishes an alert.
5. Release the hold on `100000000002` to show that an innocent receiver is freed.

### 4. Shared alert

Return to the attack lab and run "Another customer pays the same scammer". No money moves, and the result says how many banks reported the account.

### 5. Evidence

On the investigator screen, open the case, build and anchor the file, check it, then check the altered copy. The altered copy fails. A downloaded file can be edited and checked the same way.

### 6. Customer screen, if asked

Sign in on the Bank tab as `asha`, add `100000000002` as a payee and pay. A large payment to a new payee shows the warning or the hold.

## Questions judges may ask

**Is any of this real money?** No. Banks, accounts and money are simulated.

**Why a ledger and not a shared database?** Banks should not have to trust one operator to keep alerts and fingerprints unaltered. The prototype runs a single local node, so a real deployment needs a permissioned network with a key for each bank.

**Where is the AI?** An Isolation Forest adds points for unusual patterns. It is trained on synthetic data, and fixed rules carry most of the score.

**What if the bank service is hacked?** It cannot approve payments. It holds neither the guard key, the device key nor the PIN, and its database login cannot reach guard or network data.

**Can an innocent person lose access to money?** Only the traced amount is held. A reviewer can release it, and an unconfirmed hold expires after 24 hours.

**Can the PIN or password be guessed?** The PIN locks after 5 wrong tries, and sign in allows 5 attempts a minute for each name.

**What if the ledger is down?** Payments ask the customer to confirm, because other banks' reports cannot be checked. Evidence cannot be anchored until it returns.

**How was security tested?** An audit against the OWASP Top 10:2025, with security tests that run on every pull request. See the [audit](audit.md).

**What can it not stop?** Malware that controls the customer device can request a signature for a false payment. See [security](security.md) for all known limits.
