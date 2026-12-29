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

## Known limits

- Malware that controls the customer device can request a signature for a false payment.
- An attacker who can replace a registered device key can sign payments.
- A stolen guard key removes the guard check.
- A compromised bank service can register its own device key. Paying a new receiver from it needs the PIN, which the bank service never holds, but a usual amount to a known receiver passes.
- A held payment does not reserve the money.
- A script injected into the page could sign with the device key, although it cannot copy the key.
- The web server relays the PIN to the guard.
- The PIN locks after 5 wrong attempts and has no reset.
- Reviewers share one token.
- All services share one database login, so a compromised service can edit other schemas. Separate logins are needed before the enforcement claim holds against a compromised bank service.
- Cash withdrawn before tagging cannot be slowed.
- The risk model is trained on synthetic data only.
- Shared hashes are only as private as the shared key.

## Rules

- Never commit keys or secrets.
- Never log PINs or private keys.
- Use synthetic data only.
