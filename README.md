# TraceShield

Stop the theft. Trace the rest.

A banking security prototype that checks every payment before money leaves, and traces and slows stolen funds that get through. All banks, accounts and money are simulated.

## Documentation

See [docs](docs/).

## Run

```bash
cp .env.example .env
docker compose up --build
```

Web app: http://localhost:5173. Use `localhost`, because browsers only allow signing there or over HTTPS.

Demo users are `asha`, `ravi` and `meera`, with the `DEMO_PASSWORD` and `DEMO_PIN` from `.env`. Paying with `DEMO_PANIC_PIN` holds the money while the screen shows it as sent. Reviewing held payments needs the `REVIEW_TOKEN`.

The app has three tabs: Bank, Investigator and Attack lab. [docs/demo.md](docs/demo.md) walks through the full demo.

Reset the data with `docker compose down -v`. If your `.env` is older than this version, add the missing lines from `.env.example`, then reset the data.
