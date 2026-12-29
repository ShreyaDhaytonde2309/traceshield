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
    status text NOT NULL
);

CREATE TABLE guard.decisions (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    intent_id uuid NOT NULL REFERENCES guard.intents,
    outcome text NOT NULL,
    reason text,
    signature text,
    decided_at timestamptz NOT NULL DEFAULT now()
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
    settled_at timestamptz NOT NULL DEFAULT now()
);

INSERT INTO network.accounts (number, bank_code, balance_paise) VALUES
    ('100000000001', 'BANK-A', 20000000),
    ('100000000002', 'BANK-A', 5000000),
    ('200000000001', 'BANK-B', 1000000);
