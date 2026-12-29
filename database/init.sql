CREATE SCHEMA bank;
CREATE SCHEMA guard;
CREATE SCHEMA network;

CREATE TABLE bank.customers (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text NOT NULL UNIQUE,
    password_hash text NOT NULL,
    account_number text NOT NULL UNIQUE
);

CREATE TABLE bank.sessions (
    token_hash text PRIMARY KEY,
    customer_id integer NOT NULL REFERENCES bank.customers,
    expires_at timestamptz NOT NULL
);

CREATE TABLE bank.payees (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id integer NOT NULL REFERENCES bank.customers,
    account_number text NOT NULL,
    added_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (customer_id, account_number)
);

CREATE TABLE bank.devices (
    id uuid PRIMARY KEY,
    customer_id integer NOT NULL REFERENCES bank.customers,
    public_key text NOT NULL,
    registered_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE guard.intents (
    id uuid PRIMARY KEY,
    payload jsonb NOT NULL,
    nonce text NOT NULL UNIQUE,
    expires_at timestamptz NOT NULL,
    status text NOT NULL,
    device_signature text
);

CREATE TABLE guard.decisions (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    intent_id uuid NOT NULL REFERENCES guard.intents,
    outcome text NOT NULL,
    reason text,
    score integer,
    reasons jsonb,
    signature text,
    decided_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE guard.pins (
    account_number text PRIMARY KEY,
    pin_hash text NOT NULL,
    panic_pin_hash text NOT NULL,
    failed_attempts integer NOT NULL DEFAULT 0
);

CREATE TABLE network.accounts (
    number text PRIMARY KEY,
    bank_code text NOT NULL,
    balance_paise bigint NOT NULL CHECK (balance_paise >= 0)
);

CREATE TABLE network.transfers (
    id uuid PRIMARY KEY,
    from_account text NOT NULL REFERENCES network.accounts,
    to_account text NOT NULL REFERENCES network.accounts,
    amount_paise bigint NOT NULL CHECK (amount_paise > 0),
    settled_at timestamptz NOT NULL DEFAULT now(),
    status text NOT NULL DEFAULT 'settled'
        CHECK (status IN ('settled', 'held', 'reversed'))
);

INSERT INTO network.accounts (number, bank_code, balance_paise) VALUES
    ('100000000001', 'BANK-A', 20000000),
    ('100000000002', 'BANK-A', 5000000),
    ('200000000001', 'BANK-B', 1000000);

INSERT INTO network.transfers (id, from_account, to_account, amount_paise, settled_at)
SELECT gen_random_uuid(), '100000000001', '100000000002', amount, now() - age * interval '1 day'
FROM (VALUES (200000, 30), (350000, 24), (400000, 17), (500000, 10), (800000, 3))
    AS history (amount, age);
