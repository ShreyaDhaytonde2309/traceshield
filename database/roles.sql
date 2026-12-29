\getenv bank_password BANK_DB_PASSWORD
\getenv guard_password GUARD_DB_PASSWORD
\getenv network_password NETWORK_DB_PASSWORD

CREATE ROLE bank_service LOGIN PASSWORD :'bank_password';
CREATE ROLE guard_service LOGIN PASSWORD :'guard_password';
CREATE ROLE network_service LOGIN PASSWORD :'network_password';

GRANT USAGE ON SCHEMA bank TO bank_service, guard_service, network_service;
GRANT USAGE ON SCHEMA guard TO guard_service;
GRANT USAGE ON SCHEMA network TO network_service;

GRANT SELECT, INSERT ON bank.customers, bank.sessions, bank.payees, bank.devices
    TO bank_service;
GRANT DELETE ON bank.sessions TO bank_service;

GRANT SELECT (id, account_number) ON bank.customers TO guard_service, network_service;
GRANT SELECT (id, customer_id, public_key) ON bank.devices
    TO guard_service, network_service;

GRANT SELECT, INSERT, UPDATE ON guard.intents, guard.pins TO guard_service;
GRANT SELECT, INSERT ON guard.decisions TO guard_service;

GRANT SELECT, UPDATE ON network.accounts TO network_service;
GRANT SELECT, INSERT, UPDATE ON network.transfers, network.cases, network.tags
    TO network_service;
GRANT INSERT ON network.evidence TO network_service;
