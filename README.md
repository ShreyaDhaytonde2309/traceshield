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

Web app: http://localhost:5173

Demo users are `asha`, `ravi` and `meera`, with the `DEMO_PASSWORD` from `.env`.

Reset the data with `docker compose down -v`.
