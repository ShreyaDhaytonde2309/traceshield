# Setup and troubleshooting

## Requirements

- Docker with Compose v2
- About 3 GB of free disk space
- Free port 5173
- A current browser. Signing uses Ed25519 in Web Crypto, which older browsers do not support

## Run

```bash
cp .env.example .env
docker compose up --build
```

Open http://localhost:5173. The first start downloads and builds the images, so it takes a few minutes. Only the web app is published, on `127.0.0.1`, so other devices on the network cannot reach it.

## Settings

All settings are in `.env`. The values in `.env.example` are for a local demo only.

| Setting | Used for |
|---|---|
| POSTGRES_PASSWORD | Database administrator |
| BANK_DB_PASSWORD | Bank service database login |
| GUARD_DB_PASSWORD | Guard service database login |
| NETWORK_DB_PASSWORD | Network service database login |
| DEMO_PASSWORD | Password of every demo customer |
| DEMO_PIN | Payment PIN, 6 digits |
| DEMO_PANIC_PIN | Panic PIN, 6 digits, different from the payment PIN |
| REVIEW_TOKEN | Investigator screen |
| ALERT_KEY | Shared key for hashing account numbers on the ledger |

Passwords and PINs are stored when the data is first created. After changing them, reset the data.

## Demo accounts

| Name | Account | Bank | Role in the demo |
|---|---|---|---|
| asha | 100000000001 | BANK-A | Main customer, has payment history |
| ravi | 100000000002 | BANK-A | Receiver, later an innocent holder of traced money |
| sunil | 100000000003 | BANK-A | Theft victim in the seeded case |
| meera | 200000000001 | BANK-B | Second customer for the shared alert |
| vikram | 200000000002 | BANK-B | First receiver of the stolen money |
| kiran | 200000000003 | BANK-B | Second receiver, part withdrawn as cash |
| dev | 200000000004 | BANK-B | Scammer account |

## Reset the data

```bash
docker compose down -v
```

```bash
docker compose up --build
```

Run both before every rehearsal. Attacks and reviews change balances, reports and PIN counters.

## Troubleshooting

| Problem | Fix |
|---|---|
| `set ... in .env` | Add the missing line from `.env.example` |
| `port is already allocated` | Stop the program using that port, then start again |
| Sign in or PIN fails after editing `.env` | Reset the data |
| "open this page on localhost or over HTTPS to sign payments" | Use `localhost`, not an IP address |
| "PIN locked" | The PIN was wrong 5 times. Reset the data |
| "too many attempts, try again in a minute" | Wait one minute, then sign in with the right password |
| Attack results differ from the demo script | Reset the data and run them in order |
| "shared ledger unavailable" after restarting the ledger | Run `docker compose up -d` again. Earlier alerts and fingerprints are gone |

Logs for one service:

```bash
docker compose logs guard
```

## Checks

The same checks run on every pull request.

| Check | Command |
|---|---|
| Python style | `ruff check services` and `ruff format --check services` |
| Web build | `npm ci && npm run build` in `web` |
| Contract build | `npm ci && npm run build` in `ledger` |
| Containers | `docker compose up -d --build --wait`, then requests to each service through the web app |
