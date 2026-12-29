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
    settled_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    status text NOT NULL DEFAULT 'settled'
        CHECK (status IN ('settled', 'held', 'reversed'))
);

CREATE TABLE network.cases (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    transfer_id uuid NOT NULL UNIQUE REFERENCES network.transfers,
    amount_paise bigint NOT NULL CHECK (amount_paise > 0),
    status text NOT NULL DEFAULT 'open',
    opened_at timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE TABLE network.tags (
    case_id integer NOT NULL REFERENCES network.cases,
    account_number text NOT NULL REFERENCES network.accounts,
    amount_paise bigint NOT NULL CHECK (amount_paise > 0),
    expires_at timestamptz NOT NULL,
    status text NOT NULL DEFAULT 'held'
        CHECK (status IN ('held', 'confirmed', 'released')),
    released_at timestamptz,
    PRIMARY KEY (case_id, account_number)
);

CREATE TABLE network.evidence (
    case_id integer NOT NULL REFERENCES network.cases,
    report jsonb NOT NULL,
    fingerprint text PRIMARY KEY,
    anchored_tx text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ON bank.sessions (expires_at);
CREATE INDEX ON guard.intents ((payload->>'device_id')) WHERE status = 'settled';
CREATE INDEX ON guard.intents ((payload->>'from_account'));
CREATE INDEX ON guard.intents (status)
    WHERE status IN ('held', 'releasing', 'panic_approved', 'panic_held');
CREATE INDEX ON guard.decisions (intent_id);
CREATE INDEX ON network.transfers (from_account, settled_at);
CREATE INDEX ON network.transfers (to_account, settled_at);
CREATE INDEX ON network.transfers (settled_at) WHERE status = 'settled';
CREATE INDEX ON network.tags (account_number);

INSERT INTO network.accounts (number, bank_code, balance_paise) VALUES
    ('100000000001', 'BANK-A', 20000000),
    ('100000000002', 'BANK-A', 5000000),
    ('200000000001', 'BANK-B', 1000000),
    ('100000000003', 'BANK-A', 2000000),
    ('200000000002', 'BANK-B', 1500000),
    ('200000000003', 'BANK-B', 3000000),
    ('200000000004', 'BANK-B', 2300000),
    ('000000000000', 'CASH', 2000000);

INSERT INTO network.transfers (id, from_account, to_account, amount_paise, settled_at)
SELECT gen_random_uuid(), '100000000001', '100000000002', amount, now() - age * interval '1 day'
FROM (VALUES (200000, 30), (350000, 24), (400000, 17), (500000, 10), (800000, 3))
    AS history (amount, age);

INSERT INTO network.transfers (id, from_account, to_account, amount_paise, settled_at)
SELECT id, from_account, to_account, amount, now() - minutes * interval '1 minute'
FROM (VALUES
    ('00000000-0000-4000-8000-000000000001'::uuid, '100000000003', '200000000002', 8000000, 60),
    ('00000000-0000-4000-8000-000000000002', '200000000002', '200000000003', 4500000, 50),
    ('00000000-0000-4000-8000-000000000003', '200000000002', '200000000004', 3000000, 48),
    ('00000000-0000-4000-8000-000000000004', '200000000003', '000000000000', 2000000, 40),
    ('00000000-0000-4000-8000-000000000005', '200000000004', '100000000002', 1200000, 30)
) AS theft (id, from_account, to_account, amount, minutes);
