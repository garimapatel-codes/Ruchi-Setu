-- Ruchi-Setu SQLite schema. Owner: Data & tools. Changes need team agreement.
-- Money = integer paise. Dates = 'YYYY-MM-DD'. Timestamps = 'YYYY-MM-DDTHH:MM:SS'.
-- JSON columns hold values that match the Pydantic models in models.py.

PRAGMA foreign_keys = ON;


CREATE TABLE IF NOT EXISTS sellers (
    id                     INTEGER PRIMARY KEY,
    name                   TEXT NOT NULL,
    phone                  TEXT NOT NULL UNIQUE,
    address                TEXT NOT NULL,
    email                  TEXT NOT NULL UNIQUE,
    password_hash          TEXT NOT NULL,
    business_name          TEXT NOT NULL,
    annual_turnover_paise  INTEGER,
    fssai_number           TEXT,
    fssai_type             TEXT NOT NULL DEFAULT 'unknown',
    fssai_valid_until      TEXT,
    fssai_verified         INTEGER NOT NULL DEFAULT 0,
    certificate_path       TEXT,
    customer_care          TEXT
);


CREATE TABLE IF NOT EXISTS products (
    id                     INTEGER PRIMARY KEY,
    seller_id              INTEGER NOT NULL REFERENCES sellers(id),
    code                   TEXT NOT NULL,           -- e.g. 'MNG', used in batch numbers
    name                   TEXT NOT NULL,
    veg                    INTEGER NOT NULL,
    ingredients_json       TEXT NOT NULL,           -- list[Ingredient]
    allergens_json         TEXT NOT NULL DEFAULT '[]',
    allergens_confirmed    INTEGER NOT NULL DEFAULT 0,
    storage_instructions   TEXT,
    shelf_life_days        INTEGER,                 -- from seller, never guessed
    batch_yield_g          INTEGER,                 -- finished weight of one batch
    nutrition_json         TEXT,                    -- NutritionPer100g
    nutrition_is_estimate  INTEGER NOT NULL DEFAULT 1,
    prices_confirmed       INTEGER NOT NULL DEFAULT 0,
    story                  TEXT,
    UNIQUE (seller_id, code)
);

CREATE TABLE IF NOT EXISTS pack_sizes (
    id               INTEGER PRIMARY KEY,
    product_id       INTEGER NOT NULL REFERENCES products(id),
    label            TEXT NOT NULL,                 -- '200 g jar'
    net_qty_g        INTEGER NOT NULL,
    mrp_paise        INTEGER,                       -- printed on label, fixed per pack
    units_per_batch  INTEGER
);

CREATE TABLE IF NOT EXISTS batches (
    id            INTEGER PRIMARY KEY,
    batch_no      TEXT NOT NULL UNIQUE,             -- RS-MNG-261126-01
    product_id    INTEGER NOT NULL REFERENCES products(id),
    pack_size_id  INTEGER NOT NULL REFERENCES pack_sizes(id),
    made_on       TEXT NOT NULL,
    best_before   TEXT NOT NULL,
    qty_made      INTEGER NOT NULL,
    qty_left      INTEGER NOT NULL CHECK (qty_left >= 0)
);

CREATE TABLE IF NOT EXISTS buyers (
    id         INTEGER PRIMARY KEY,
    seller_id  INTEGER NOT NULL REFERENCES sellers(id),
    name       TEXT NOT NULL,
    phone      TEXT NOT NULL,
    UNIQUE (seller_id, phone)
);

CREATE TABLE IF NOT EXISTS orders (
    id             INTEGER PRIMARY KEY,
    seller_id      INTEGER NOT NULL REFERENCES sellers(id),
    buyer_id       INTEGER REFERENCES buyers(id),   -- NULL while awaiting_buyer_phone
    channel        TEXT NOT NULL DEFAULT 'whatsapp', -- whatsapp | web
    delivery_date  TEXT NOT NULL,
    status         TEXT NOT NULL DEFAULT 'awaiting_confirm',
    created_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS order_items (
    id                INTEGER PRIMARY KEY,
    order_id          INTEGER NOT NULL REFERENCES orders(id),
    product_id        INTEGER NOT NULL REFERENCES products(id),
    pack_size_id      INTEGER NOT NULL REFERENCES pack_sizes(id),
    quantity          INTEGER NOT NULL CHECK (quantity > 0),
    sale_price_paise  INTEGER NOT NULL              -- defaults to MRP, may be lower, never higher
);

CREATE TABLE IF NOT EXISTS order_allocations (
    order_item_id  INTEGER NOT NULL REFERENCES order_items(id),
    batch_id       INTEGER NOT NULL REFERENCES batches(id),
    qty            INTEGER NOT NULL CHECK (qty > 0),
    PRIMARY KEY (order_item_id, batch_id)
);

CREATE TABLE IF NOT EXISTS labels (
    id             INTEGER PRIMARY KEY,
    order_item_id  INTEGER NOT NULL REFERENCES order_items(id),
    batch_id       INTEGER NOT NULL REFERENCES batches(id),
    pdf_path       TEXT NOT NULL,
    qr_url         TEXT NOT NULL,
    created_at     TEXT NOT NULL,
    approved_at    TEXT
);

-- Cost inputs per pack (packaging, gas, labour), set once by the seller.
CREATE TABLE IF NOT EXISTS cost_settings (
    pack_size_id     INTEGER PRIMARY KEY REFERENCES pack_sizes(id),
    packaging_paise  INTEGER NOT NULL DEFAULT 0,
    fuel_paise       INTEGER NOT NULL DEFAULT 0,
    labour_paise     INTEGER NOT NULL DEFAULT 0,
    margin_percent   INTEGER NOT NULL DEFAULT 20
);

-- Where each seller is in a conversation (owned by orchestrator).
CREATE TABLE IF NOT EXISTS conversation_state (
    phone       TEXT PRIMARY KEY,
    state       TEXT NOT NULL DEFAULT 'idle',
    context     TEXT NOT NULL DEFAULT '{}',         -- JSON, e.g. {"order_id": 42}
    updated_at  TEXT NOT NULL
);

-- Every message in and out, for debugging and the demo.
CREATE TABLE IF NOT EXISTS messages (
    id            INTEGER PRIMARY KEY,
    direction     TEXT NOT NULL,                      -- in | out
    channel       TEXT NOT NULL DEFAULT 'whatsapp',
    phone         TEXT NOT NULL,
    kind          TEXT NOT NULL,
    body          TEXT,
    media_id      TEXT,
    wamid         TEXT,
    status        TEXT,                               -- sent | delivered | read | failed | auth_error | account_locked | rate_limited | network_error
    error_code    INTEGER,
    error_message TEXT,
    created_at    TEXT NOT NULL
);

-- Warn the seller when sellable jars of a pack fall below this level.
-- No row = the default level (10). `alerted` = a warning was sent and stock
-- hasn't been topped up since, so it isn't sent again.
CREATE TABLE IF NOT EXISTS stock_alert_levels (
    pack_size_id  INTEGER PRIMARY KEY REFERENCES pack_sizes(id),
    alert_below   INTEGER NOT NULL CHECK (alert_below >= 0),
    alerted       INTEGER NOT NULL DEFAULT 0
);

-- Which Telegram chat belongs to which phone number (set when the person
-- taps "Share my phone number" in the bot).
CREATE TABLE IF NOT EXISTS telegram_links (
    chat_id     INTEGER PRIMARY KEY,
    phone       TEXT NOT NULL UNIQUE,
    linked_at   TEXT NOT NULL
);

-- Deduplication and processing status for incoming WhatsApp webhooks.
CREATE TABLE IF NOT EXISTS webhook_events (
    message_id  TEXT PRIMARY KEY,
    phone       TEXT NOT NULL,
    status      TEXT NOT NULL,                      -- pending | processed | failed
    error       TEXT,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);

-- Meta WhatsApp Cloud API delivery status notifications.
CREATE TABLE IF NOT EXISTS whatsapp_statuses (
    id            INTEGER PRIMARY KEY,
    wamid         TEXT NOT NULL,
    recipient_id  TEXT,
    status        TEXT NOT NULL,                      -- sent | delivered | read | failed
    error_code    INTEGER,
    error_message TEXT,
    error_details TEXT,
    timestamp     TEXT NOT NULL,
    created_at    TEXT NOT NULL
);

-- Stock corrections made from the website (counted jars differ from the app).
CREATE TABLE IF NOT EXISTS stock_adjustments (
    id          INTEGER PRIMARY KEY,
    batch_id    INTEGER NOT NULL REFERENCES batches(id),
    old_qty     INTEGER NOT NULL,
    new_qty     INTEGER NOT NULL,
    reason      TEXT,
    created_at  TEXT NOT NULL
);

-- Forgot-password links. Only a hash of the token is stored; one use, 30 minutes.
CREATE TABLE IF NOT EXISTS password_resets (
    id          INTEGER PRIMARY KEY,
    seller_id   INTEGER NOT NULL REFERENCES sellers(id),
    token_hash  TEXT NOT NULL UNIQUE,
    expires_at  TEXT NOT NULL,
    used        INTEGER NOT NULL DEFAULT 0
);
