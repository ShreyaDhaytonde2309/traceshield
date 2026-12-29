# Security

## Threats and controls

| Threat | Control |
|---|---|
| Changed amount or receiver | Device signature over exact fields |
| Replayed payment | One-time value and expiry |
| Bank service compromised | Network requires device and guard signatures |
| Stolen password | New device and behaviour raise risk, PIN required |
| Customer under threat | Panic PIN returns the normal screen and holds the money |
| False accusation | Only the tagged amount is held, tags expire, review is required |
| Altered evidence | Fingerprint anchored on the ledger |
| Mule account reused against another bank | Shared alert warns or holds the next payment |

## Known limits

- Malware that controls the customer device can request a signature for a false payment.
- An attacker who can replace a registered device key can sign payments.
- A stolen guard key removes the guard check.
- A compromised bank service can register its own device key, but every payment also needs the PIN, which the bank service never holds.
- A held payment does not reserve the money.
- A script injected into the page could sign with the device key, although it cannot copy the key.
- The web server relays the PIN to the guard.
- A panic hold is visible to anyone who can check that the receiver got nothing.
- The panic alert is the reviewer list and a server log line. Family members are not notified.
- The PIN locks after 5 wrong attempts and has no reset.
- Reviewers share one token.
- All services share one database login, so a compromised service can edit other schemas. Separate logins are needed before the enforcement claim holds against a compromised bank service.
- Cash withdrawn before tagging cannot be slowed.
- The trail counts reported money as leaving first, so an account's own money sent after receiving it can be traced as stolen.
- Two cases that cover the same money can count it twice, and hold more than was stolen.
- A held payment from an account under a case cannot be released until the case tag is lifted.
- An innocent receiver stays limited until a reviewer releases the tag or it expires.
- Tags are placed only when the case opens. Money that moves after a tag is released or expires is traced but not held again.
- The risk model is trained on synthetic data only.
- Shared hashes are only as private as the shared key.
- The customer screen, investigator screen and attack lab are one web app for the demonstration. A real deployment serves them separately and does not ship the attack lab.
- The ledger is a single local development chain held in memory. Restarting it erases alerts and fingerprints until they are published again.
- The ledger node signs for any caller that can reach it, so bank identity is not proven. A real deployment needs a permissioned network with a key for each bank.
- If the ledger cannot be reached, payments continue without the shared alert signal.

## Rules

- Never commit keys or secrets.
- Never log PINs or private keys.
- Use synthetic data only.
