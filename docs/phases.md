# Phases

Each step has one branch and one pull request, squash merged. Branches are never deleted.

| Phase | Step | Branch | Done when |
|---|---|---|---|
| Design | 1 | docs/architecture | Documents reviewed |
| Foundation | 2 | chore/project-setup | All services start and checks pass |
| Foundation | 3 | feat/fake-bank | A transfer between two accounts settles |
| Prevention | 4 | feat/signed-payments | A changed payment is rejected |
| Prevention | 5 | feat/risk-engine | An unusual payment is held |
| Prevention | 6 | feat/bank-ui | A customer can pay from the browser |
| Prevention | 7 | feat/panic-pin | A panic payment is held silently |
| Recovery | 8 | feat/money-trail | The path of stolen money is shown |
| Recovery | 9 | feat/sticky-money | Only the tagged amount is held |
| Recovery | 10 | feat/shared-ledger | A second bank sees the alert |
| Demo | 11 | feat/demo-dashboard | The full demo runs end to end |
| Hardening | 12 | fix/database-logins | A service cannot change another service's data |
| Demo | 13 | feat/interface-redesign | The demo can be followed from the screens |
| Hardening | 14 | fix/submission-review | Review findings are fixed and checked |
| Hardening | 15 | fix/owasp-audit | Audit findings are fixed and covered by tests |
