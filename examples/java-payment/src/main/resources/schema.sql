CREATE TABLE IF NOT EXISTS lab_accounts (
    merchant varchar(16) PRIMARY KEY,
    opening_balance bigint NOT NULL CHECK (opening_balance BETWEEN 0 AND 1000000000000000000),
    available bigint NOT NULL CHECK (available >= 0),
    reserved bigint NOT NULL CHECK (reserved >= 0),
    captured bigint NOT NULL CHECK (captured >= 0),
    CHECK (available + reserved + captured = opening_balance)
);
INSERT INTO lab_accounts VALUES ('alpha',100,100,0,0),('beta',100,100,0,0) ON CONFLICT DO NOTHING;

CREATE TABLE IF NOT EXISTS lab_payments (
    id uuid PRIMARY KEY,
    merchant varchar(16) NOT NULL REFERENCES lab_accounts(merchant),
    idempotency_key varchar(64) NOT NULL,
    amount bigint NOT NULL CHECK (amount BETWEEN 1 AND 1000000000000000000),
    currency varchar(8) NOT NULL CHECK (currency = 'LABUSD'),
    state varchar(16) NOT NULL CHECK (state IN ('RESERVED','CAPTURED','RELEASED')),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (merchant,idempotency_key)
);

CREATE TABLE IF NOT EXISTS lab_outbox (
    event_id varchar(64) PRIMARY KEY,
    payment_id uuid NOT NULL REFERENCES lab_payments(id),
    merchant varchar(16) NOT NULL,
    payload jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    published_at timestamptz,
    lease_token uuid,
    lease_until timestamptz,
    attempts integer NOT NULL DEFAULT 0,
    blocked boolean NOT NULL DEFAULT false,
    last_error varchar(64)
);
CREATE INDEX IF NOT EXISTS lab_outbox_pending ON lab_outbox(created_at,event_id) WHERE published_at IS NULL AND NOT blocked;
