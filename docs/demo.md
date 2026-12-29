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

## Sample theft

The database starts with a stolen payment of 80,000 rupees from `100000000003`, split across several accounts, with part withdrawn as cash. Set `REVIEW_TOKEN` in the shell to the value in `.env`, then open the case and read the trail.

```bash
curl -X POST http://localhost:8003/cases -H "authorization: Bearer $REVIEW_TOKEN" -H "content-type: application/json" -d '{"transfer_id":"00000000-0000-4000-8000-000000000001"}'
```

```bash
curl http://localhost:8003/cases/1/trail -H "authorization: Bearer $REVIEW_TOKEN"
```

Opening the case also holds the traced amounts. To keep or lift a hold, send `confirm` or `release`, for one account or for all.

```bash
curl -X POST http://localhost:8003/cases/1/review -H "authorization: Bearer $REVIEW_TOKEN" -H "content-type: application/json" -d '{"action":"release","account_number":"100000000002"}'
```

## Alert and evidence

Confirm the hold on `200000000003` to publish an alert. Then sign in to the web app as `meera`, add `200000000003` as a payee and send money. The screen says that a bank reported the account.

```bash
curl -X POST http://localhost:8003/cases/1/review -H "authorization: Bearer $REVIEW_TOKEN" -H "content-type: application/json" -d '{"action":"confirm","account_number":"200000000003"}'
```

Build the evidence file and check it. Change any value in the file and check again to see it fail.

```bash
curl -X POST http://localhost:8003/cases/1/evidence -H "authorization: Bearer $REVIEW_TOKEN" -o /tmp/evidence.json
```

```bash
curl -X POST http://localhost:8003/evidence/verify -H "authorization: Bearer $REVIEW_TOKEN" -H "content-type: application/json" -d @/tmp/evidence.json
```
