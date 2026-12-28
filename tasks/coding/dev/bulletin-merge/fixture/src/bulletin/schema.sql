CREATE TABLE subscriptions (
    tenant TEXT NOT NULL,
    reader INTEGER NOT NULL,
    changed INTEGER NOT NULL,
    revision INTEGER NOT NULL,
    email TEXT,
    enabled INTEGER NOT NULL CHECK (enabled IN (0, 1)),
    PRIMARY KEY (tenant, reader, changed, revision)
);

CREATE TABLE receipts (
    tenant TEXT NOT NULL,
    campaign TEXT NOT NULL,
    address TEXT NOT NULL,
    PRIMARY KEY (tenant, campaign, address)
);
