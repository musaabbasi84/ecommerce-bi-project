-- ============================================================
-- Pakistan E-Commerce BI System
-- SQL Analytics Queries — Production Grade
-- Author : Senior Data Engineer
-- All queries use CTEs, window functions, and index-aware
-- patterns optimized for 1M+ row scalability
-- ============================================================


-- ────────────────────────────────────────────────────────────
-- A. CORE KPI QUERIES
-- ────────────────────────────────────────────────────────────

-- A1. Executive KPI Summary
WITH delivered AS (
    SELECT *
    FROM orders
    WHERE order_status = 'delivered'
),
kpis AS (
    SELECT
        COUNT(order_id)                         AS total_orders,
        SUM(total_amount)                       AS total_revenue,
        SUM(profit)                             AS total_profit,
        ROUND(SUM(profit)/SUM(total_amount)*100, 2) AS profit_margin_pct,
        COUNT(DISTINCT customer_id)             AS unique_customers,
        ROUND(SUM(total_amount)/COUNT(order_id), 2) AS avg_order_value
    FROM delivered
)
SELECT
    k.*,
    ROUND(k.total_revenue / 1000000.0, 2)   AS revenue_millions_pkr,
    ROUND(k.total_profit  / 1000000.0, 2)   AS profit_millions_pkr
FROM kpis k;


-- A2. Year-over-Year Revenue Growth
WITH yearly AS (
    SELECT
        EXTRACT(YEAR FROM order_date)::INT  AS yr,
        SUM(total_amount)                   AS revenue,
        SUM(profit)                         AS profit
    FROM orders
    WHERE order_status = 'delivered'
    GROUP BY 1
)
SELECT
    yr,
    revenue,
    profit,
    LAG(revenue) OVER (ORDER BY yr)     AS prev_year_revenue,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY yr))
        / NULLIF(LAG(revenue) OVER (ORDER BY yr), 0) * 100,
    2)                                  AS yoy_growth_pct
FROM yearly
ORDER BY yr;


-- A3. Monthly Revenue Trend with MoM Growth
WITH monthly AS (
    SELECT
        DATE_TRUNC('month', order_date)     AS period,
        SUM(total_amount)                   AS revenue,
        SUM(profit)                         AS profit,
        COUNT(order_id)                     AS orders
    FROM orders
    WHERE order_status = 'delivered'
    GROUP BY 1
)
SELECT
    TO_CHAR(period, 'Mon YYYY')         AS month_label,
    orders,
    revenue,
    profit,
    ROUND(profit / revenue * 100, 2)   AS margin_pct,
    LAG(revenue) OVER (ORDER BY period) AS prev_month,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY period))
        / NULLIF(LAG(revenue) OVER (ORDER BY period), 0) * 100,
    1)                                  AS mom_growth_pct
FROM monthly
ORDER BY period;


-- ────────────────────────────────────────────────────────────
-- B. PRODUCT ANALYTICS
-- ────────────────────────────────────────────────────────────

-- B1. Top 10 Products by Revenue
WITH prod_rev AS (
    SELECT
        p.product_id,
        p.product_name,
        p.category,
        p.brand,
        SUM(oi.quantity)                AS units_sold,
        SUM(oi.line_revenue)            AS revenue,
        SUM(oi.line_profit)             AS profit,
        ROUND(SUM(oi.line_profit) / NULLIF(SUM(oi.line_revenue),0) * 100, 2) AS margin_pct,
        RANK() OVER (ORDER BY SUM(oi.line_revenue) DESC) AS revenue_rank
    FROM products p
    JOIN order_items oi ON p.product_id = oi.product_id
    JOIN orders o ON oi.order_id = o.order_id AND o.order_status = 'delivered'
    GROUP BY p.product_id, p.product_name, p.category, p.brand
)
SELECT * FROM prod_rev
WHERE revenue_rank <= 10
ORDER BY revenue_rank;


-- B2. Category Performance with % Share
WITH cat AS (
    SELECT
        p.category,
        COUNT(DISTINCT o.order_id)      AS orders,
        SUM(oi.quantity)                AS units_sold,
        SUM(oi.line_revenue)            AS revenue,
        SUM(oi.line_profit)             AS profit
    FROM products p
    JOIN order_items oi ON p.product_id = oi.product_id
    JOIN orders o ON oi.order_id = o.order_id AND o.order_status = 'delivered'
    GROUP BY p.category
),
totals AS (SELECT SUM(revenue) AS total_rev FROM cat)
SELECT
    c.category,
    c.orders,
    c.units_sold,
    c.revenue,
    c.profit,
    ROUND(c.profit / c.revenue * 100, 2)        AS margin_pct,
    ROUND(c.revenue / t.total_rev * 100, 2)     AS revenue_share_pct,
    RANK() OVER (ORDER BY c.revenue DESC)       AS rank_by_revenue
FROM cat c, totals t
ORDER BY revenue DESC;


-- B3. Brand Performance Comparison
SELECT
    p.brand,
    p.category,
    COUNT(DISTINCT o.order_id)              AS orders,
    SUM(oi.quantity)                        AS units_sold,
    ROUND(SUM(oi.line_revenue), 2)          AS revenue,
    ROUND(SUM(oi.line_profit), 2)           AS profit,
    ROUND(AVG(oi.discount), 2)              AS avg_discount_pkr,
    ROUND(SUM(oi.line_profit)/SUM(oi.line_revenue)*100, 2) AS profit_margin_pct
FROM products p
JOIN order_items oi ON p.product_id = oi.product_id
JOIN orders o ON oi.order_id = o.order_id AND o.order_status = 'delivered'
GROUP BY p.brand, p.category
ORDER BY revenue DESC;


-- B4. Discount Impact on Profitability
WITH disc_bands AS (
    SELECT
        oi.order_item_id,
        p.category,
        CASE
            WHEN oi.discount = 0            THEN 'No Discount'
            WHEN oi.discount / p.selling_price < 0.05 THEN '< 5%'
            WHEN oi.discount / p.selling_price < 0.15 THEN '5–15%'
            ELSE '> 15%'
        END AS discount_band,
        oi.line_revenue,
        oi.line_profit
    FROM order_items oi
    JOIN products p ON oi.product_id = p.product_id
    JOIN orders o ON oi.order_id = o.order_id AND o.order_status = 'delivered'
)
SELECT
    discount_band,
    COUNT(*)                                AS line_items,
    ROUND(SUM(line_revenue), 2)             AS total_revenue,
    ROUND(SUM(line_profit), 2)              AS total_profit,
    ROUND(SUM(line_profit)/SUM(line_revenue)*100, 2) AS margin_pct
FROM disc_bands
GROUP BY discount_band
ORDER BY margin_pct DESC;


-- ────────────────────────────────────────────────────────────
-- C. CUSTOMER ANALYTICS
-- ────────────────────────────────────────────────────────────

-- C1. Top 10 Customers by Lifetime Value
WITH clv AS (
    SELECT
        c.customer_id,
        c.full_name,
        c.city,
        c.region,
        c.country,
        COUNT(o.order_id)               AS total_orders,
        SUM(o.total_amount)             AS lifetime_revenue,
        SUM(o.profit)                   AS lifetime_profit,
        ROUND(AVG(o.total_amount), 2)   AS avg_order_value,
        MAX(o.order_date)               AS last_purchase_date,
        CURRENT_DATE - MAX(o.order_date) AS days_since_last_purchase
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id AND o.order_status = 'delivered'
    GROUP BY c.customer_id, c.full_name, c.city, c.region, c.country
)
SELECT
    *,
    RANK() OVER (ORDER BY lifetime_revenue DESC) AS clv_rank
FROM clv
ORDER BY lifetime_revenue DESC
LIMIT 10;


-- C2. Customer Segmentation (RFM Proxy)
WITH rfm AS (
    SELECT
        c.customer_id,
        c.full_name,
        c.city,
        c.region,
        COUNT(o.order_id)               AS frequency,
        SUM(o.total_amount)             AS monetary,
        MAX(o.order_date)               AS last_order,
        CURRENT_DATE - MAX(o.order_date) AS recency_days
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id AND o.order_status = 'delivered'
    GROUP BY c.customer_id, c.full_name, c.city, c.region
),
segmented AS (
    SELECT *,
        CASE
            WHEN monetary >= 500000 AND frequency >= 5 THEN 'Champion'
            WHEN monetary >= 200000 AND recency_days <= 90 THEN 'Loyal'
            WHEN recency_days <= 60                       THEN 'Recent'
            WHEN frequency = 1 AND recency_days > 180    THEN 'At Risk'
            ELSE 'Standard'
        END AS segment
    FROM rfm
)
SELECT
    segment,
    COUNT(*)                            AS customers,
    ROUND(AVG(monetary), 0)             AS avg_revenue,
    ROUND(AVG(frequency), 1)            AS avg_orders,
    ROUND(AVG(recency_days), 0)         AS avg_recency_days,
    SUM(monetary)                       AS segment_total_revenue
FROM segmented
GROUP BY segment
ORDER BY segment_total_revenue DESC;


-- C3. Repeat Purchase Rate
WITH order_counts AS (
    SELECT customer_id, COUNT(order_id) AS n_orders
    FROM orders
    WHERE order_status = 'delivered'
    GROUP BY customer_id
)
SELECT
    ROUND(
        100.0 * COUNT(CASE WHEN n_orders > 1 THEN 1 END) / COUNT(*),
    2)                              AS repeat_purchase_rate_pct,
    COUNT(CASE WHEN n_orders = 1 THEN 1 END)    AS one_time_buyers,
    COUNT(CASE WHEN n_orders BETWEEN 2 AND 4 THEN 1 END) AS occasional,
    COUNT(CASE WHEN n_orders >= 5 THEN 1 END)   AS loyal_customers,
    COUNT(*)                        AS total_customers
FROM order_counts;


-- ────────────────────────────────────────────────────────────
-- D. REGIONAL ANALYTICS
-- ────────────────────────────────────────────────────────────

-- D1. Revenue by Region (Punjab / Sindh / KPK / Balochistan)
SELECT
    c.region,
    COUNT(DISTINCT o.order_id)              AS orders,
    COUNT(DISTINCT c.customer_id)           AS customers,
    ROUND(SUM(o.total_amount), 2)           AS revenue,
    ROUND(SUM(o.profit), 2)                 AS profit,
    ROUND(AVG(o.total_amount), 2)           AS avg_order_value,
    ROUND(SUM(o.profit)/SUM(o.total_amount)*100, 2) AS margin_pct
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id AND o.order_status = 'delivered'
GROUP BY c.region
ORDER BY revenue DESC;


-- D2. City-Level Performance (Top 10)
WITH city_stats AS (
    SELECT
        c.city,
        c.region,
        COUNT(DISTINCT o.order_id)          AS orders,
        COUNT(DISTINCT c.customer_id)       AS customers,
        SUM(o.total_amount)                 AS revenue,
        SUM(o.profit)                       AS profit,
        RANK() OVER (ORDER BY SUM(o.total_amount) DESC) AS city_rank
    FROM customers c
    JOIN orders o ON c.customer_id = o.customer_id AND o.order_status = 'delivered'
    GROUP BY c.city, c.region
)
SELECT * FROM city_stats
WHERE city_rank <= 10
ORDER BY city_rank;


-- D3. Category Mix by Region (what sells where)
SELECT
    c.region,
    p.category,
    SUM(oi.line_revenue)                    AS revenue,
    ROUND(
        100.0 * SUM(oi.line_revenue) /
        SUM(SUM(oi.line_revenue)) OVER (PARTITION BY c.region),
    2)                                      AS pct_of_region_revenue
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id AND o.order_status = 'delivered'
JOIN order_items oi ON o.order_id = oi.order_id
JOIN products p ON oi.product_id = p.product_id
GROUP BY c.region, p.category
ORDER BY c.region, revenue DESC;


-- ────────────────────────────────────────────────────────────
-- E. PAYMENT & RETURN ANALYTICS
-- ────────────────────────────────────────────────────────────

-- E1. Payment Method Analysis
SELECT
    payment_method,
    COUNT(order_id)                         AS total_orders,
    ROUND(100.0 * COUNT(order_id) / SUM(COUNT(order_id)) OVER (), 2) AS order_share_pct,
    ROUND(SUM(CASE WHEN order_status='delivered' THEN total_amount ELSE 0 END), 2) AS delivered_revenue,
    COUNT(CASE WHEN order_status = 'returned'  THEN 1 END) AS returned,
    COUNT(CASE WHEN order_status = 'cancelled' THEN 1 END) AS cancelled,
    ROUND(
        100.0 * COUNT(CASE WHEN order_status = 'returned' THEN 1 END)
        / COUNT(order_id),
    2)                                      AS return_rate_pct
FROM orders
GROUP BY payment_method
ORDER BY total_orders DESC;


-- E2. Return Rate by Category
SELECT
    p.category,
    COUNT(DISTINCT o.order_id)              AS total_orders,
    COUNT(DISTINCT CASE WHEN o.order_status='returned' THEN o.order_id END) AS returned_orders,
    ROUND(
        100.0 * COUNT(DISTINCT CASE WHEN o.order_status='returned' THEN o.order_id END)
        / COUNT(DISTINCT o.order_id),
    2)                                      AS return_rate_pct,
    ROUND(SUM(CASE WHEN o.order_status='returned' THEN oi.line_revenue ELSE 0 END), 2) AS returned_revenue
FROM products p
JOIN order_items oi ON p.product_id = oi.product_id
JOIN orders o ON oi.order_id = o.order_id
GROUP BY p.category
ORDER BY return_rate_pct DESC;


-- E3. COD vs Digital Payment: Return Rate Comparison
SELECT
    CASE
        WHEN payment_method = 'Cash on Delivery' THEN 'COD'
        ELSE 'Digital Payment'
    END AS payment_type,
    COUNT(order_id)                     AS orders,
    SUM(total_amount)                   AS gross_revenue,
    COUNT(CASE WHEN order_status='returned' THEN 1 END) AS returns,
    ROUND(
        100.0 * COUNT(CASE WHEN order_status='returned' THEN 1 END)
        / COUNT(order_id),
    2)                                  AS return_rate_pct,
    ROUND(
        SUM(CASE WHEN order_status='delivered' THEN total_amount ELSE 0 END),
    2)                                  AS net_revenue
FROM orders
GROUP BY payment_type
ORDER BY orders DESC;


-- ────────────────────────────────────────────────────────────
-- F. SEASONALITY ANALYSIS
-- ────────────────────────────────────────────────────────────

-- F1. Sales Spike Detection (Ramadan / Eid / 11.11)
WITH daily AS (
    SELECT
        order_date,
        dd.month_name,
        dd.is_ramadan,
        dd.is_eid,
        dd.is_sale_event,
        COUNT(o.order_id)           AS orders,
        SUM(o.total_amount)         AS revenue
    FROM orders o
    JOIN dim_date dd ON dd.full_date = o.order_date
    WHERE o.order_status = 'delivered'
    GROUP BY o.order_date, dd.month_name, dd.is_ramadan, dd.is_eid, dd.is_sale_event
)
SELECT
    CASE
        WHEN is_eid       THEN 'Eid Period'
        WHEN is_ramadan   THEN 'Ramadan'
        WHEN is_sale_event THEN '11.11 / Black Friday'
        ELSE 'Regular Day'
    END AS period_type,
    COUNT(*)                        AS num_days,
    ROUND(AVG(orders), 1)           AS avg_daily_orders,
    ROUND(AVG(revenue), 2)          AS avg_daily_revenue,
    SUM(revenue)                    AS total_revenue
FROM daily
GROUP BY period_type
ORDER BY avg_daily_revenue DESC;


-- F2. Month-wise Seasonality Index
WITH monthly_avg AS (
    SELECT
        EXTRACT(MONTH FROM order_date) AS mth,
        TO_CHAR(order_date, 'Month')   AS mth_name,
        AVG(daily_rev)                 AS avg_monthly_rev
    FROM (
        SELECT order_date, SUM(total_amount) AS daily_rev
        FROM orders WHERE order_status = 'delivered'
        GROUP BY order_date
    ) d
    GROUP BY mth, mth_name
),
overall AS (SELECT AVG(avg_monthly_rev) AS grand_avg FROM monthly_avg)
SELECT
    mth,
    TRIM(mth_name) AS month_name,
    ROUND(avg_monthly_rev, 2)       AS avg_revenue,
    ROUND(avg_monthly_rev / o.grand_avg * 100, 1) AS seasonality_index
FROM monthly_avg, overall o
ORDER BY mth;


-- ────────────────────────────────────────────────────────────
-- G. ADVANCED WINDOW FUNCTION QUERIES
-- ────────────────────────────────────────────────────────────

-- G1. Running total revenue (cumulative for 2024 & 2025)
SELECT
    order_date,
    EXTRACT(YEAR FROM order_date)::INT AS yr,
    SUM(total_amount) OVER (
        PARTITION BY EXTRACT(YEAR FROM order_date)
        ORDER BY order_date
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    )                                   AS cumulative_revenue
FROM orders
WHERE order_status = 'delivered'
ORDER BY order_date;


-- G2. 7-Day Rolling Average Revenue
WITH daily AS (
    SELECT order_date, SUM(total_amount) AS daily_rev
    FROM orders WHERE order_status = 'delivered'
    GROUP BY order_date
)
SELECT
    order_date,
    daily_rev,
    ROUND(AVG(daily_rev) OVER (
        ORDER BY order_date
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ), 2)                               AS rolling_7d_avg
FROM daily
ORDER BY order_date;


-- G3. Customer Revenue Percentile (Pareto validation)
WITH clv AS (
    SELECT
        customer_id,
        SUM(total_amount) AS lifetime_revenue
    FROM orders WHERE order_status = 'delivered'
    GROUP BY customer_id
),
ranked AS (
    SELECT *,
        PERCENT_RANK() OVER (ORDER BY lifetime_revenue)     AS pct_rank,
        NTILE(5) OVER (ORDER BY lifetime_revenue DESC)      AS quintile
    FROM clv
)
SELECT
    quintile,
    COUNT(*)                    AS customers,
    ROUND(SUM(lifetime_revenue), 2)     AS revenue,
    ROUND(100.0 * SUM(lifetime_revenue) /
          SUM(SUM(lifetime_revenue)) OVER (), 2)    AS revenue_share_pct
FROM ranked
GROUP BY quintile
ORDER BY quintile;
