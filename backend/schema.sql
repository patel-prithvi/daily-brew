-- Daily Brew Part C SQLite Schema
-- Note: All ISO 8601 timestamps (YYYY-MM-DDTHH:MM:SS) represent Indian local time (IST, UTC+05:30).

CREATE TABLE IF NOT EXISTS customers (
    customer_phone TEXT PRIMARY KEY NOT NULL,
    customer_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY NOT NULL,
    customer_phone TEXT NOT NULL,
    created_at TEXT NOT NULL,
    shipped_at TEXT,
    status TEXT NOT NULL CHECK (status IN ('packed', 'shipped', 'delivered', 'returned')),
    courier TEXT,
    awb TEXT UNIQUE,
    pincode TEXT NOT NULL,
    items TEXT NOT NULL,
    total INTEGER NOT NULL CHECK (total >= 0),
    FOREIGN KEY (customer_phone) REFERENCES customers (customer_phone),
    CHECK (
        (status = 'packed' AND shipped_at IS NULL AND courier IS NULL AND awb IS NULL)
        OR (
            status IN ('shipped', 'delivered', 'returned')
            AND shipped_at IS NOT NULL AND shipped_at != ''
            AND courier IS NOT NULL AND courier != ''
            AND awb IS NOT NULL AND awb != ''
        )
    ),
    CHECK (shipped_at IS NULL OR shipped_at >= created_at)
);

CREATE TABLE IF NOT EXISTS tickets (
    ticket_id TEXT PRIMARY KEY NOT NULL,
    customer_phone TEXT NOT NULL,
    created_at TEXT NOT NULL,
    channel TEXT NOT NULL CHECK (channel IN ('whatsapp', 'email', 'web')),
    message TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('open', 'closed')),
    FOREIGN KEY (customer_phone) REFERENCES customers (customer_phone)
);

CREATE INDEX IF NOT EXISTS idx_orders_customer_created
    ON orders (customer_phone, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_orders_status_shipped
    ON orders (status, shipped_at);

CREATE INDEX IF NOT EXISTS idx_tickets_status_customer
    ON tickets (status, customer_phone);

CREATE INDEX IF NOT EXISTS idx_tickets_status_created
    ON tickets (status, created_at DESC);
