-- ============================================================
-- Pakistan E-Commerce BI System
-- PostgreSQL Schema: Normalized (OLTP) + Star Schema (OLAP)
-- Author : Senior Data Engineer
-- Version: 1.0.0
-- ============================================================

-- ────────────────────────────────────────────────────────────
-- 0. EXTENSIONS
-- ────────────────────────────────────────────────────────────
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pg_trgm;        -- fuzzy search on names

-- ────────────────────────────────────────────────────────────
-- 1. NORMALIZED RELATIONAL SCHEMA (OLTP)
-- ────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS regions (
    region_id       VARCHAR(6)   PRIMARY KEY,
    region_name     VARCHAR(50)  NOT NULL,
    city            VARCHAR(60)  NOT NULL,
    country_group   VARCHAR(20)  NOT NULL DEFAULT 'Pakistan',
    UNIQUE (city)
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id     VARCHAR(8)   PRIMARY KEY,
    full_name       VARCHAR(100) NOT NULL,
    email           VARCHAR(150) UNIQUE NOT NULL,
    phone_number    VARCHAR(20),
    country         VARCHAR(50)  NOT NULL DEFAULT 'Pakistan',
    region          VARCHAR(50)  NOT NULL,
    city            VARCHAR(60)  NOT NULL,
    signup_date     DATE         NOT NULL,
    created_at      TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_cust_city FOREIGN KEY (city) REFERENCES regions (city)
);

CREATE TABLE IF NOT EXISTS products (
    product_id      VARCHAR(6)   PRIMARY KEY,
    product_name    VARCHAR(200) NOT NULL,
    category        VARCHAR(60)  NOT NULL,
    brand           VARCHAR(60)  NOT NULL,
    cost_price      NUMERIC(12,2) NOT NULL CHECK (cost_price > 0),
    selling_price   NUMERIC(12,2) NOT NULL CHECK (selling_price >= cost_price),
    is_active       BOOLEAN      DEFAULT TRUE,
    created_at      TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS orders (
    order_id        VARCHAR(12)  PRIMARY KEY,
    customer_id     VARCHAR(8)   NOT NULL REFERENCES customers(customer_id),
    order_date      DATE         NOT NULL,
    payment_method  VARCHAR(30)  NOT NULL,
    order_status    VARCHAR(20)  NOT NULL CHECK (order_status IN ('delivered','pending','returned','cancelled')),
    total_amount    NUMERIC(14,2) NOT NULL CHECK (total_amount >= 0),
    profit          NUMERIC(14,2),
    profit_margin_pct NUMERIC(6,2),
    year            SMALLINT     GENERATED ALWAYS AS (EXTRACT(YEAR  FROM order_date)::SMALLINT) STORED,
    month           SMALLINT     GENERATED ALWAYS AS (EXTRACT(MONTH FROM order_date)::SMALLINT) STORED,
    created_at      TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS order_items (
    order_item_id   VARCHAR(12)  PRIMARY KEY,
    order_id        VARCHAR(12)  NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
    product_id      VARCHAR(6)   NOT NULL REFERENCES products(product_id),
    quantity        SMALLINT     NOT NULL CHECK (quantity > 0),
    unit_price      NUMERIC(12,2) NOT NULL,
    discount        NUMERIC(10,2) NOT NULL DEFAULT 0,
    line_revenue    NUMERIC(14,2) GENERATED ALWAYS AS (unit_price * quantity) STORED,
    line_profit     NUMERIC(14,2),
    created_at      TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
);

-- ────────────────────────────────────────────────────────────
-- 2. INDEXING STRATEGY (performance-critical)
-- ────────────────────────────────────────────────────────────

-- Orders: most queried columns
CREATE INDEX IF NOT EXISTS idx_orders_date       ON orders(order_date);
CREATE INDEX IF NOT EXISTS idx_orders_customer   ON orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_status     ON orders(order_status);
CREATE INDEX IF NOT EXISTS idx_orders_year_month ON orders(year, month);
CREATE INDEX IF NOT EXISTS idx_orders_payment    ON orders(payment_method);

-- Order Items: joins
CREATE INDEX IF NOT EXISTS idx_items_order   ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_items_product ON order_items(product_id);

-- Customers: search
CREATE INDEX IF NOT EXISTS idx_cust_city   ON customers(city);
CREATE INDEX IF NOT EXISTS idx_cust_region ON customers(region);
CREATE INDEX IF NOT EXISTS idx_cust_name   ON customers USING gin(full_name gin_trgm_ops);

-- Products: category/brand filters
CREATE INDEX IF NOT EXISTS idx_prod_category ON products(category);
CREATE INDEX IF NOT EXISTS idx_prod_brand    ON products(brand);

-- ────────────────────────────────────────────────────────────
-- 3. STAR SCHEMA (OLAP / BI Layer)
-- ────────────────────────────────────────────────────────────

-- Dimension: Date
CREATE TABLE IF NOT EXISTS dim_date (
    date_id         INT          PRIMARY KEY,   -- YYYYMMDD
    full_date       DATE         NOT NULL UNIQUE,
    day             SMALLINT     NOT NULL,
    month           SMALLINT     NOT NULL,
    month_name      VARCHAR(12)  NOT NULL,
    quarter         SMALLINT     NOT NULL,
    year            SMALLINT     NOT NULL,
    day_of_week     VARCHAR(12)  NOT NULL,
    is_weekend      BOOLEAN      NOT NULL DEFAULT FALSE,
    is_ramadan      BOOLEAN      NOT NULL DEFAULT FALSE,
    is_eid          BOOLEAN      NOT NULL DEFAULT FALSE,
    is_sale_event   BOOLEAN      NOT NULL DEFAULT FALSE
);

-- Dimension: Customer (denormalized for BI speed)
CREATE TABLE IF NOT EXISTS dim_customer (
    customer_id     VARCHAR(8)   PRIMARY KEY,
    full_name       VARCHAR(100),
    email           VARCHAR(150),
    country         VARCHAR(50),
    region          VARCHAR(50),
    city            VARCHAR(60),
    signup_date     DATE,
    customer_segment VARCHAR(20) DEFAULT 'Standard'  -- High-Value / Standard / Occasional
);

-- Dimension: Product
CREATE TABLE IF NOT EXISTS dim_product (
    product_id      VARCHAR(6)   PRIMARY KEY,
    product_name    VARCHAR(200),
    category        VARCHAR(60),
    brand           VARCHAR(60),
    cost_price      NUMERIC(12,2),
    selling_price   NUMERIC(12,2),
    gross_margin_pct NUMERIC(6,2)
        GENERATED ALWAYS AS (
            ROUND((selling_price - cost_price) / selling_price * 100, 2)
        ) STORED
);

-- Dimension: Region
CREATE TABLE IF NOT EXISTS dim_region (
    region_id       VARCHAR(6)   PRIMARY KEY,
    region_name     VARCHAR(50),
    city            VARCHAR(60),
    country_group   VARCHAR(20)
);

-- Fact: Sales
CREATE TABLE IF NOT EXISTS fact_sales (
    fact_id         BIGSERIAL    PRIMARY KEY,
    order_id        VARCHAR(12)  NOT NULL,
    customer_id     VARCHAR(8)   REFERENCES dim_customer(customer_id),
    date_id         INT          REFERENCES dim_date(date_id),
    city            VARCHAR(60)  REFERENCES dim_region(city),
    payment_method  VARCHAR(30),
    order_status    VARCHAR(20),
    total_amount    NUMERIC(14,2),
    profit          NUMERIC(14,2),
    profit_margin_pct NUMERIC(6,2),
    total_qty       SMALLINT,
    total_items     SMALLINT,
    avg_discount    NUMERIC(10,2)
);

-- Indexes on fact table
CREATE INDEX IF NOT EXISTS idx_fact_date     ON fact_sales(date_id);
CREATE INDEX IF NOT EXISTS idx_fact_customer ON fact_sales(customer_id);
CREATE INDEX IF NOT EXISTS idx_fact_city     ON fact_sales(city);
CREATE INDEX IF NOT EXISTS idx_fact_status   ON fact_sales(order_status);
CREATE INDEX IF NOT EXISTS idx_fact_payment  ON fact_sales(payment_method);

-- ────────────────────────────────────────────────────────────
-- 4. USEFUL VIEWS (pre-computed for dashboards)
-- ────────────────────────────────────────────────────────────

-- Monthly revenue trend
CREATE OR REPLACE VIEW vw_monthly_revenue AS
SELECT
    o.year,
    o.month,
    TO_CHAR(DATE_TRUNC('month', o.order_date), 'Mon YYYY') AS period_label,
    COUNT(o.order_id)               AS total_orders,
    SUM(o.total_amount)             AS revenue,
    SUM(o.profit)                   AS profit,
    ROUND(SUM(o.profit)/NULLIF(SUM(o.total_amount),0)*100, 2) AS margin_pct
FROM orders o
WHERE o.order_status = 'delivered'
GROUP BY o.year, o.month, DATE_TRUNC('month', o.order_date)
ORDER BY o.year, o.month;

-- Customer lifetime value
CREATE OR REPLACE VIEW vw_customer_clv AS
SELECT
    c.customer_id,
    c.full_name,
    c.city,
    c.region,
    COUNT(o.order_id)               AS total_orders,
    SUM(o.total_amount)             AS lifetime_revenue,
    SUM(o.profit)                   AS lifetime_profit,
    ROUND(AVG(o.total_amount), 2)   AS avg_order_value,
    MAX(o.order_date)               AS last_order_date,
    CASE
        WHEN SUM(o.total_amount) >= 500000 THEN 'High-Value'
        WHEN SUM(o.total_amount) >= 100000 THEN 'Mid-Value'
        ELSE 'Low-Value'
    END AS customer_segment
FROM customers c
LEFT JOIN orders o ON c.customer_id = o.customer_id AND o.order_status = 'delivered'
GROUP BY c.customer_id, c.full_name, c.city, c.region;

-- Product performance
CREATE OR REPLACE VIEW vw_product_performance AS
SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.brand,
    p.selling_price,
    COUNT(oi.order_item_id)         AS times_ordered,
    SUM(oi.quantity)                AS total_units_sold,
    SUM(oi.line_revenue)            AS total_revenue,
    SUM(oi.line_profit)             AS total_profit,
    ROUND(SUM(oi.line_profit)/NULLIF(SUM(oi.line_revenue),0)*100, 2) AS profit_margin_pct
FROM products p
JOIN order_items oi ON p.product_id = oi.product_id
JOIN orders o ON oi.order_id = o.order_id AND o.order_status = 'delivered'
GROUP BY p.product_id, p.product_name, p.category, p.brand, p.selling_price;

-- ────────────────────────────────────────────────────────────
-- 5. LOAD HELPER (copy from CSV)
-- ────────────────────────────────────────────────────────────
-- Run these after generating CSVs with the ETL pipeline:
--   \COPY regions       FROM 'output_data/regions.csv'       CSV HEADER;
--   \COPY customers     FROM 'output_data/customers.csv'     CSV HEADER;
--   \COPY products      FROM 'output_data/products.csv'      CSV HEADER;
--   \COPY orders        FROM 'output_data/orders.csv'        CSV HEADER;
--   \COPY order_items   FROM 'output_data/order_items.csv'   CSV HEADER;
--   \COPY dim_date      FROM 'output_data/dim_date.csv'      CSV HEADER;
--   \COPY dim_customer  FROM 'output_data/customers.csv'     CSV HEADER;
--   \COPY dim_product   FROM 'output_data/products.csv'      CSV HEADER;
--   \COPY dim_region    FROM 'output_data/regions.csv'       CSV HEADER;
--   \COPY fact_sales    FROM 'output_data/fact_sales.csv'    CSV HEADER;
