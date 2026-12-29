# Security audit

An audit of this repository against the OWASP Top 10:2025. It covers the code, containers and build pipeline of a prototype that runs on one machine with simulated money. It is not a penetration test, and it does not show that the project is fully secure.

## Findings

Locations point to the code as it was before the fixes, at commit `27516a0`.

| ID | Category | Severity | Location | Risk | Fix |
|---|---|---|---|---|---|
| F01 | A01 Access control | Critical | `web/vite.config.js:19-20` | A crafted path such as `/api/cases/../accounts/...` returned any account's balance and history without sign in | Web server replaced by nginx, which resolves the path before matching exact routes |
| F02 | A01 Access control | High | `services/network/main.py:48,62`, `services/guard/main.py:56` | Internal endpoints accepted any caller that could reach them | They require a service token |
| F03 | A03 Supply chain | High | `ledger/package-lock.json` | A library with a published advisory, GHSA-mrhx-c7xc-m3w5 | Patched version forced, audit reports none |
| F04 | A02 Misconfiguration | Medium | `web/Dockerfile:9` | No security headers, served by a preview server | Content security policy and other headers |
| F05 | A02 Misconfiguration | Medium | `services/bank/main.py:24`, `services/guard/main.py:33`, `services/network/main.py:24` | Interactive API documents were on and reachable | Turned off |
| F06 | A02 Misconfiguration | Medium | `ledger/Dockerfile`, `compose.yaml` | The ledger ran as root, and every container shared one network | Non-root, capabilities dropped, three separate networks |
| F07 | A03 Supply chain | Medium | `services/requirements.txt`, Dockerfiles, `compose.yaml:11`, `.github/workflows/ci.yml:15` | Indirect packages, base images and build actions could change under the same name | Hashed lock files, image digests, action commits |
| F08 | A04 Cryptography | Medium | `services/common/passwords.py:8` | Password and PIN hashing cost was below the OWASP minimum | Argon2id through a maintained library |
| F09 | A06 Insecure design | Medium | `web/vite.config.js`, all services | No limit on request size or rate | Limits at the web server |
| F10 | A07 Authentication | Medium | `web/src/App.jsx:24`, `services/bank/main.py` | Signing out left the session valid for up to 30 minutes | Sign out deletes the session, expired sessions are removed |
| F11 | A09 Logging | Medium | all services, `services/Dockerfile:9` | Refused sign ins and payments were not logged, and account numbers appeared in access logs | Security events logged without account numbers, service access logs off |
| F12 | A10 Exceptional conditions | Medium | `services/guard/history.py:24-29` | If the ledger was unreachable, a reported account was paid without any sign | The customer is asked to confirm |
| F13 | A10 Exceptional conditions | Medium | `services/guard/main.py:37` | A `NaN` amount caused a server error, and errors repeated what was sent | One handler answers without the input |
| F14 | A05 Injection | Low | `services/bank/main.py:39`, `services/common/signing.py:22-23` | Account numbers accepted digits from other scripts | Only `0` to `9` |
| F15 | A10 Exceptional conditions | Low | `services/bank/main.py:77`, `services/guard/settlement.py:26` | An unexpected reply from another service caused a server error | One shared caller answers 503 |
| F16 | A10 Exceptional conditions | Low | `services/common/db.py:5-6` | A database query could wait without end | Connection, statement and lock timeouts |
| F17 | A06 Insecure design | Low | `services/network/cases.py:95`, `services/guard/reviews.py:21` | Lists grew without limit | Capped at 100 |

Database queries use parameters, the web app does not insert raw HTML, no endpoint fetches an address supplied by a user, and no untrusted data is deserialized. No finding is reported for A08.

## Performance

Median times on one laptop, with small samples. They show direction, not capacity.

| Measure | Before | After |
|---|---|---|
| Read own account | 38 ms | 24 ms |
| List cases | 24 ms | 9 ms |
| Sign in | 58 ms | 31 ms |
| Sign and pay | 139 ms | 79 ms |
| Web image size | 454 MB | 91 MB |
| Account history query, 300,000 transfers | 9.0 ms | 0.46 ms |
| Known device query, 200,000 payments | 14.6 ms | 0.02 ms |
| Payments of one account, 200,000 payments | 6.5 ms | 0.16 ms |

The changes are a database connection pool, indexes, the new hashing settings and static files served by nginx.

## Checks on every pull request

- Security and flow tests in `tests`, against the running containers
- Python lint with security rules
- Dependency audits for Python and both JavaScript projects
- A secret scan of the full history

## What remains

- Traffic is plain HTTP on one machine. A deployment needs HTTPS.
- The example secrets are public, and the reviewer token is shared. A weak token can be guessed, slowed only by the rate limit.
- Signing in needs only a password, and a signed in session can register a new device.
- The bank and guard share one service token.
- Logs stay in the containers. Nothing protects them from an administrator or raises an alert.
- The money trail reads every later transfer, which will slow down with volume.
- The ledger node signs for any caller that can reach it.
- Image digests and package pins are updated by hand.
- Base images were not scanned for vulnerabilities, and no penetration test was run.

See [security](security.md) for the limits of the design itself.
