# Demo

| Order | Action | Expected result |
|---|---|---|
| 1 | Normal payment | Settles |
| 2 | Attacker changes the receiver | Blocked |
| 3 | Customer enters the panic PIN | Looks sent, money held |
| 4 | One fraudulent payment passes | Case opened |
| 5 | Investigator opens the trail | Path and amounts shown |
| 6 | Money is tagged | Only stolen amount held |
| 7 | Second bank checks the receiver | Warning from shared alerts |
| 8 | Evidence file is created | Fingerprint anchored |

## Before you start

Run `docker compose down -v`, then `docker compose up --build`, and open http://localhost:5173. Keep `.env` at hand for the demo password, the two PINs and the reviewer token.

## Attack lab

Enter the demo password, PIN and panic PIN, then run these in order.

1. Change the receiver after signing.
2. Send the same signed payment twice.
3. Skip the guard and call the bank network.
4. Stolen password and PIN.
5. Forced to pay, customer enters the panic PIN.
6. Victim is talked into paying a scammer.

## Investigator

Sign in with the reviewer token.

1. Under held payments, return the panic payment to the sender and reject the stolen one.
2. Open a case on the 80,000 rupee transfer from `100000000003`. The database starts with this theft, split across several accounts with part withdrawn as cash.
3. Read the money trail. Only the traced amount is held in each account.
4. Confirm the hold on `200000000004`. This publishes an alert to the ledger.
5. Release the hold on `100000000002` to show that an innocent receiver is freed.

## Shared alert

Return to the attack lab and run "Another customer pays the same scammer". The payment is held because a bank reported the account.

## Evidence

On the investigator tab, build and anchor the file, check it, then check the altered copy. The altered copy fails. A downloaded file can be edited and checked the same way.
