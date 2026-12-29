# Security

## Threats and controls

| Threat | Control |
|---|---|
| Changed amount or receiver | Device signature over exact fields |
| Replayed payment | One-time value and expiry |
| Bank service compromised | Network requires device and guard signatures, and the bank database login cannot reach guard or network data |
| Stolen password | New device and behaviour raise the risk score, and a PIN is required |
| Customer under threat | Panic PIN returns the normal screen and holds the money |
| Stolen money moving on | Traced amounts are held in each account |
| False accusation | Only the traced amount is held, tags expire, review is required |
| Mule account reused against another bank | Shared alert warns or holds the next payment |
| Altered evidence | Fingerprint anchored on the ledger |
| PIN or password guessing | The PIN locks after 5 wrong attempts, and sign in allows 5 attempts a minute |
| Attack from the venue network | Only the web app is published, on the local machine |
| Crafted address reaching internal endpoints | Paths are resolved before matching, and internal endpoints need a service token |
| Request flood or oversized body | Rate and size limits at the web server |
| Copied database | Passwords and PINs are Argon2id hashes, session tokens are SHA-256 hashes |
| Token used after sign out | Signing out deletes the session |
| Injected script | Content security policy and escaped output |

## Security events

Services log refused sign ins, refused and held payments, PIN locks, panic PIN use, refused tokens, rejected input and reviewer decisions as `security_event` lines, without account numbers, PINs or passwords. The [audit](audit.md) lists what was checked.

## Known limits

### Device and sign in

- Malware that controls the customer device can request a signature for a false payment.
- A script injected into the page could sign with the device key, although it cannot copy the key.
- An attacker who can replace a registered device key can sign payments.
- A compromised bank service can register its own device key, but every payment also needs the PIN, which the bank service never holds.
- The web server relays the PIN to the guard.
- The PIN locks after 5 wrong attempts and has no reset.
- The sign in limit is kept in memory for each name. It clears on restart, and anyone can delay a named customer's sign in for a minute.
- Signing in needs only a password, and a signed in session can register a new device.
- A six digit PIN can be guessed offline by anyone who copies the database.

### Holds and tracing

- A payment held for review does not reserve the money.
- A panic hold is visible to anyone who can check that the receiver got nothing.
- The panic alert is the review queue and a server log line. Family members are not notified.
- Cash withdrawn before tagging cannot be recovered.
- The trail counts reported money as leaving first, so an account's own money sent after receiving it can be traced as stolen.
- Two cases that cover the same money can count it twice, and hold more than was stolen.
- A held payment from an account under a case cannot be released until the case tag is lifted.
- An innocent receiver stays limited until a reviewer releases the tag or it expires.
- Tags are placed only when the case opens. Money that moves after a tag is released or expires is traced but not held again.

### Ledger

- The ledger is a single local development chain held in memory. Restarting it erases all alerts and fingerprints. `docker compose up -d` deploys the contract again and alerts can be published again through the API, but fingerprints of earlier evidence files cannot be restored.
- The ledger node signs for any caller that can reach it, so bank identity is not proven. A real deployment needs a permissioned network with a key for each bank.
- If the ledger cannot be reached, payments ask for confirmation, and reports from other banks are not seen.
- Shared hashes are only as private as the shared key.

### Demo setup

- A stolen guard key removes the guard check.
- The database administrator account can change any record, and all schemas sit on one server.
- Reviewers share one token.
- The bank and guard share one service token, so a compromised bank service can read any account on the network service.
- Connections are plain HTTP on one machine. A deployment needs HTTPS.
- The values in `.env.example` are public. Use long random values anywhere others can reach the app.
- Security events stay in container logs. Nothing protects them from an administrator or raises an alert.
- The web app forwards settlement requests to the network so that the attack lab can show a bypass being refused. Both signatures are still required.
- The customer screen, investigator screen and attack lab are one web app. A real deployment serves them separately and does not ship the attack lab.
- The risk model is trained on synthetic data only.

## Rules

- Never commit keys or secrets.
- Never log PINs, private keys or account numbers.
- Use synthetic data only.
