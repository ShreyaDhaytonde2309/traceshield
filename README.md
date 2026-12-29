# TraceShield

**Stop the theft. Trace the rest.**

[![ci](https://github.com/ShreyaDhaytonde2309/traceshield/actions/workflows/ci.yml/badge.svg)](https://github.com/ShreyaDhaytonde2309/traceshield/actions/workflows/ci.yml)

A banking security prototype. It checks every payment before money leaves. When a fraud still gets through, it follows the money and holds only the stolen amount. All banks, accounts and money are simulated.

![Overview screen](docs/images/overview.jpg)

## What it does

| Stage | Feature | Result |
|---|---|---|
| Prevent | Signed payments | A changed receiver or amount is blocked |
| Prevent | Risk engine | Unusual payments wait for the customer or a reviewer |
| Protect | Panic PIN | Looks sent under threat, while the money is held |
| Recover | Money trail | Shows where the stolen money is now |
| Recover | Sticky money | Holds only the traced amount |
| Share | Shared ledger | Other banks are warned, and evidence is fingerprinted |

## How it works

```mermaid
flowchart LR
    device[Customer device] -->|signed payment| guard[Guard]
    guard -->|approval or hold order| network[Bank network]
    network --> trail[Money trail and holds]
    guard <-->|fraud alerts| ledger[Shared ledger]
    trail --> ledger
```

The bank network moves money only when the device signature and the guard approval both match.

## Run it

You need Docker.

```bash
cp .env.example .env
docker compose up --build
```

Open http://localhost:5173. Use `localhost`, because browsers allow signing only there or over HTTPS. Only this web app is published, and only on your own machine. [Setup and troubleshooting](docs/setup.md) lists the requirements, settings and demo accounts.

| Screen | Sign in with values from `.env` |
|---|---|
| Bank | Name `asha`, `ravi` or `meera`, `DEMO_PASSWORD`, then `DEMO_PIN` to pay |
| Investigator | `REVIEW_TOKEN` |
| Attack lab | `DEMO_PASSWORD`, `DEMO_PIN`, `DEMO_PANIC_PIN` |

Reset the data with `docker compose down -v`. If your `.env` is older than this version, add the missing lines from `.env.example`, then reset.

## Screens

**Attack lab** attacks the running system and shows what the server answered.

![Attack lab](docs/images/attack-lab.jpg)

**Investigator** draws where reported money went and what is held.

![Money trail](docs/images/money-trail.jpg)

## Documentation

| Document | Contents |
|---|---|
| [Overview](docs/overview.md) | Problem, solution and features |
| [Setup](docs/setup.md) | Requirements, settings, demo accounts and troubleshooting |
| [Architecture](docs/architecture.md) | Components, flows and diagrams |
| [Demo](docs/demo.md) | Step by step script and likely questions |
| [Security](docs/security.md) | Threats, controls and known limits |
| [API](docs/api.md) | Endpoints and contract functions |
| [Data model](docs/data-model.md) | Tables and database logins |
| [Phases](docs/phases.md) | Build order, one branch per step |

## Project layout

| Folder | Contents |
|---|---|
| `web` | React app: overview, bank, investigator and attack lab screens |
| `services` | Bank, guard and network services with their shared code |
| `ledger` | Solidity alert registry and the local chain |
| `database` | Tables, seed data and service logins |
| `docs` | Documents and screenshots |

This is a demonstration prototype. Read the [known limits](docs/security.md#known-limits) before judging what it protects against.

## Built with

React, FastAPI, scikit-learn, NetworkX, PostgreSQL, Solidity, Hardhat and Docker.
