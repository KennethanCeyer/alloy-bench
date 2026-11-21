-- Analytical HTAP Benchmark Schema (TPC-H inspired, wide fact table)
-- Designed to test row-store vs columnar-store projection, predicate pushdown,
-- star-schema hash joins, and index point lookups.

DROP TABLE IF EXISTS order_lineitems CASCADE;
DROP TABLE IF EXISTS orders CASCADE;
DROP TABLE IF EXISTS customers CASCADE;
DROP TABLE IF EXISTS products CASCADE;

CREATE TABLE customers (
    customer_id     INTEGER PRIMARY KEY,
    region          VARCHAR(24) NOT NULL,
    segment         VARCHAR(24) NOT NULL,
    tier            SMALLINT NOT NULL,
    created_date    DATE NOT NULL,
    account_balance NUMERIC(12, 2) NOT NULL,
    profile_note    TEXT NOT NULL
);

CREATE TABLE products (
    product_id      INTEGER PRIMARY KEY,
    category        VARCHAR(32) NOT NULL,
    subcategory     VARCHAR(32) NOT NULL,
    brand           VARCHAR(32) NOT NULL,
    unit_cost       NUMERIC(10, 2) NOT NULL,
    list_price      NUMERIC(10, 2) NOT NULL,
    sku_description TEXT NOT NULL
);

CREATE TABLE orders (
    order_id        BIGINT PRIMARY KEY,
    customer_id     INTEGER NOT NULL,
    order_date      DATE NOT NULL,
    order_status    CHAR(1) NOT NULL,
    order_priority  VARCHAR(16) NOT NULL,
    total_amount    NUMERIC(12, 2) NOT NULL,
    channel         VARCHAR(16) NOT NULL,
    order_comment   TEXT NOT NULL
);

-- Wide fact table (16 columns) to expose row-store page read amplification
-- vs columnar projection when analytical queries touch 3-5 columns.
CREATE TABLE order_lineitems (
    lineitem_id       BIGINT NOT NULL,
    order_id          BIGINT NOT NULL,
    product_id        INTEGER NOT NULL,
    line_number       SMALLINT NOT NULL,
    quantity          SMALLINT NOT NULL,
    extended_price    NUMERIC(12, 2) NOT NULL,
    discount          NUMERIC(5, 4) NOT NULL,
    tax               NUMERIC(5, 4) NOT NULL,
    return_flag       CHAR(1) NOT NULL,
    line_status       CHAR(1) NOT NULL,
    ship_date         DATE NOT NULL,
    commit_date       DATE NOT NULL,
    receipt_date      DATE NOT NULL,
    ship_mode         VARCHAR(16) NOT NULL,
    ship_instructions VARCHAR(48) NOT NULL,
    comment_text      TEXT NOT NULL
);

-- Deterministic bulk data generation (200K customers, 50K products, 2M orders, 10M lineitems)
INSERT INTO customers
SELECT
    g AS customer_id,
    (ARRAY['APAC','EMEA','NA-EAST','NA-WEST','LATAM'])[(g % 5) + 1] AS region,
    (ARRAY['ENTERPRISE','MIDMARKET','SMB','CONSUMER','PUBLIC'])[(g % 5) + 1] AS segment,
    ((g % 4) + 1)::SMALLINT AS tier,
    DATE '2021-01-01' + ((g * 7) % 1460) AS created_date,
    ROUND(((g * 137) % 50000)::NUMERIC / 10.0, 2) AS account_balance,
    'Customer profile record #' || g || ' region=' || (g % 5) || ' padding=' || repeat('x', 48)
FROM generate_series(1, 200000) AS g;

INSERT INTO products
SELECT
    g AS product_id,
    (ARRAY['COMPUTE','STORAGE','NETWORK','DATABASE','SECURITY','AI-ML','ANALYTICS','OBSERVABILITY'])[(g % 8) + 1] AS category,
    'SUBCAT-' || ((g % 32) + 1) AS subcategory,
    'BRAND-' || ((g % 20) + 1) AS brand,
    ROUND((15 + ((g * 19) % 450))::NUMERIC, 2) AS unit_cost,
    ROUND((25 + ((g * 29) % 750))::NUMERIC, 2) AS list_price,
    'SKU specification ' || g || ' ' || repeat('p', 64)
FROM generate_series(1, 50000) AS g;

INSERT INTO orders
SELECT
    g AS order_id,
    ((g * 31) % 200000) + 1 AS customer_id,
    DATE '2023-01-01' + ((g * 13) % 1095) AS order_date,
    (ARRAY['F','O','P'])[(g % 3) + 1] AS order_status,
    (ARRAY['1-URGENT','2-HIGH','3-MEDIUM','4-NOT SPECIFIED','5-LOW'])[(g % 5) + 1] AS order_priority,
    ROUND((50 + ((g * 97) % 12000))::NUMERIC / 1.0, 2) AS total_amount,
    (ARRAY['DIRECT','PARTNER','MARKETPLACE','SELF-SERVE'])[(g % 4) + 1] AS channel,
    'Order audit trail entry #' || g || ' ' || repeat('o', 40)
FROM generate_series(1, 2000000) AS g;

INSERT INTO order_lineitems
SELECT
    g AS lineitem_id,
    ((g - 1) / 5) + 1 AS order_id,
    ((g * 17) % 50000) + 1 AS product_id,
    (((g - 1) % 5) + 1)::SMALLINT AS line_number,
    ((g % 50) + 1)::SMALLINT AS quantity,
    ROUND((((g % 50) + 1) * (20 + ((g * 23) % 500)))::NUMERIC, 2) AS extended_price,
    ROUND(((g % 11)::NUMERIC / 100.0), 4) AS discount,
    ROUND(((g % 9)::NUMERIC / 100.0), 4) AS tax,
    (ARRAY['R','A','N'])[(g % 3) + 1] AS return_flag,
    (ARRAY['O','F'])[(g % 2) + 1] AS line_status,
    DATE '2023-01-01' + ((g * 11) % 1095) AS ship_date,
    DATE '2023-01-01' + ((g * 11) % 1095) + 3 AS commit_date,
    DATE '2023-01-01' + ((g * 11) % 1095) + 7 AS receipt_date,
    (ARRAY['AIR','SHIP','RAIL','TRUCK','MAIL','FOB','REG AIR'])[(g % 7) + 1] AS ship_mode,
    (ARRAY['DELIVER IN PERSON','COLLECT COD','NONE','TAKE BACK RETURN'])[(g % 4) + 1] AS ship_instructions,
    'Fulfillment telemetry payload #' || g || ' carrier=' || (g % 7) || ' ' || repeat('m', 72)
FROM generate_series(1, 10000000) AS g;

ALTER TABLE order_lineitems ADD PRIMARY KEY (lineitem_id);
CREATE INDEX idx_lineitems_order_id ON order_lineitems (order_id);
CREATE INDEX idx_lineitems_ship_date ON order_lineitems (ship_date);
CREATE INDEX idx_orders_customer_id ON orders (customer_id);
CREATE INDEX idx_orders_order_date ON orders (order_date);

VACUUM ANALYZE customers;
VACUUM ANALYZE products;
VACUUM ANALYZE orders;
VACUUM ANALYZE order_lineitems;
