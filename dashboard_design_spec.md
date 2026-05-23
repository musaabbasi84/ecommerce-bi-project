# Pakistan E-Commerce BI — Dashboard Design Specification
## Power BI / Tableau Implementation Guide
**Version:** 1.0.0 | **Author:** Senior BI Engineer

---

## Overview

This document specifies the complete dashboard design for the Pakistan E-Commerce BI System.
The dashboard follows a **storytelling flow**: Overview → Problem Detection → Root Cause → Deep Dive → Action.

### Data Source Connections

| Source | Table / View | Refresh Mode |
|---|---|---|
| PostgreSQL | `fact_sales` | Scheduled (daily) |
| PostgreSQL | `dim_customer` | Scheduled (weekly) |
| PostgreSQL | `dim_product` | On-demand |
| PostgreSQL | `dim_date` | Static (pre-loaded) |
| PostgreSQL | `dim_region` | Static |
| PostgreSQL | `vw_monthly_revenue` | Scheduled (daily) |
| PostgreSQL | `vw_product_performance` | Scheduled (daily) |
| PostgreSQL | `vw_customer_clv` | Scheduled (weekly) |

### Relationships (Star Schema)
```
fact_sales.customer_id  → dim_customer.customer_id
fact_sales.date_id      → dim_date.date_id
fact_sales.city         → dim_region.city
order_items.product_id  → dim_product.product_id
order_items.order_id    → fact_sales.order_id
```

---

## Global Filter Panel (All Pages)

Implement as a collapsible side panel or top filter bar visible on every page.

| Filter | Field | Type | Default |
|---|---|---|---|
| Date Range | `dim_date.full_date` | Date slicer | Last 12 months |
| Year | `dim_date.year` | Dropdown | All |
| City | `dim_region.city` | Multi-select | All |
| Region | `dim_region.region_name` | Multi-select | All |
| Category | `dim_product.category` | Multi-select | All |
| Brand | `dim_product.brand` | Multi-select | All |
| Payment Method | `fact_sales.payment_method` | Multi-select | All |
| Order Status | `fact_sales.order_status` | Toggle buttons | Delivered only |

**Power BI implementation:** Use a Bookmark panel with "Reset Filters" button.
**Tableau implementation:** Use a Global Filter Action + parameter-driven dashboard.

---

## Color Palette (Apply Consistently)

| Usage | Hex | Name |
|---|---|---|
| Primary metric / Revenue | `#1D9E75` | Pakistan Teal |
| Secondary / Profit | `#185FA5` | Corporate Blue |
| Warning / Returns | `#EF9F27` | Amber |
| Danger / Cancellations | `#D85A30` | Coral |
| Neutral / Background | `#F1EFE8` | Warm Gray |
| Text Primary | `#2C2C2A` | Near Black |
| Text Secondary | `#888780` | Muted Gray |
| COD highlight | `#7F77DD` | Purple |
| Fashion category | `#D4537E` | Pink |

---

## PAGE 1: Executive Dashboard

**Narrative:** "How is the business performing overall?"
**Audience:** CEO, CFO, VP Operations

### Layout Structure

```
┌──────────────────────────────────────────────────────┐
│  HEADER: Logo | Date Range Slicer | Last Refreshed   │
├────────┬────────┬────────┬────────┬────────┬─────────┤
│Revenue │ Profit │Margin% │ Orders │Return% │   COD%  │
│  KPI   │  KPI   │  KPI   │  KPI   │  KPI   │   KPI   │
├────────┴────────┴────────┴──────────────────┬────────┤
│                                              │ Order  │
│   Monthly Revenue + Profit Line Chart        │ Status │
│   (Jan 2024 – Dec 2025, bars + line)        │  Donut │
│                                              │        │
├──────────────────────────┬───────────────────┴────────┤
│  Revenue by City         │  Revenue by Category       │
│  Horizontal Bar Chart    │  Treemap                   │
│  (Top 10 cities)         │  (7 categories)            │
└──────────────────────────┴────────────────────────────┘
```

### KPI Cards (Row 1) — 6 cards

| Card | Measure | Format | Trend Indicator |
|---|---|---|---|
| Total Revenue | `SUM(fact_sales[total_amount])` | PKR X.XM | vs prior period % |
| Total Profit | `SUM(fact_sales[profit])` | PKR X.XM | vs prior period % |
| Profit Margin | `[Profit] / [Revenue] * 100` | X.X% | Arrow up/down |
| Total Orders | `COUNTROWS(fact_sales)` | X,XXX | vs prior period |
| Return Rate | `[Returned] / [Total] * 100` | X.X% | Arrow (lower = better) |
| COD Share | `[COD Orders] / [Total] * 100` | X.X% | Neutral |

**Power BI DAX measures:**
```dax
Total Revenue =
CALCULATE(
    SUM(fact_sales[total_amount]),
    fact_sales[order_status] = "delivered"
)

Profit Margin % =
DIVIDE([Total Profit], [Total Revenue], 0) * 100

Return Rate % =
DIVIDE(
    CALCULATE(COUNTROWS(fact_sales), fact_sales[order_status] = "returned"),
    COUNTROWS(fact_sales),
    0
) * 100

Revenue vs Prior Period % =
VAR current = [Total Revenue]
VAR prior = CALCULATE([Total Revenue], DATEADD(dim_date[full_date], -1, YEAR))
RETURN DIVIDE(current - prior, prior, 0) * 100

COD Share % =
DIVIDE(
    CALCULATE(COUNTROWS(fact_sales), fact_sales[payment_method] = "Cash on Delivery"),
    COUNTROWS(fact_sales),
    0
) * 100
```

### Monthly Revenue Trend Chart

- **Type:** Combo chart — Clustered bars (Revenue) + Line (Profit)
- **X-Axis:** `dim_date[month_name] & " " & dim_date[year]`
- **Bar:** `[Total Revenue]` — color `#1D9E75`
- **Line:** `[Total Profit]` — color `#185FA5`, weight 2pt
- **Secondary Y-axis:** Profit line
- **Annotations:** Add reference line at `AVG([Total Revenue])`. Label Nov 2024 and Apr 2024 peaks.
- **Conditional formatting on bars:** Color bars `#D85A30` if month = November (sale events)

### Revenue by City — Horizontal Bar

- **Type:** Horizontal bar chart, sorted descending
- **Values:** `[Total Revenue]`
- **Category:** `dim_region[city]`
- **Top N filter:** Top 10 by Revenue
- **Data labels:** PKR values formatted as `X.XM`
- **Color rule:** Karachi/Lahore → `#1D9E75`; UK/UAE → `#EF9F27`; others → `#185FA5`

### Revenue by Category — Treemap

- **Type:** Treemap
- **Values:** `[Total Revenue]`
- **Category:** `dim_product[category]`
- **Color saturation:** `[Profit Margin %]` — darker = higher margin
- **Tooltip:** Revenue, Profit, Margin%, Units Sold

---

## PAGE 2: Sales Performance

**Narrative:** "Where are we growing and where are we losing?"
**Audience:** Sales Manager, Regional Head

### Layout Structure

```
┌──────────────────────────────────────────────────────┐
│  YoY Growth % | Best Month | Worst Month | MoM Δ    │
├─────────────────────────┬────────────────────────────┤
│  Daily Revenue          │  Payment Method Split      │
│  Area Chart (2 years)   │  100% Stacked Bar by Month │
│  with 7-day rolling avg │                            │
├─────────────────────────┼────────────────────────────┤
│  Seasonality Index      │  Return Rate by Payment    │
│  Column Chart by Month  │  Method — Bar Chart        │
├─────────────────────────┴────────────────────────────┤
│  Region Heat Map (Pakistan)                           │
│  City bubbles sized by Revenue on map visual         │
└──────────────────────────────────────────────────────┘
```

### Daily Revenue Area Chart

- **Type:** Area chart with dual series
- **Series 1:** `[Daily Revenue]` 2024 — `#1D9E75` fill with 40% opacity
- **Series 2:** `[Daily Revenue]` 2025 — `#185FA5` fill with 40% opacity
- **Analytics line:** 7-day rolling average per series
- **Zoom slider:** Enable range brush/scroll on X-axis
- **Reference bands:** Shade Ramadan period (light amber), Eid days (coral), November sale events (teal)

**DAX — 7-day rolling average:**
```dax
Rolling 7D Revenue =
CALCULATE(
    [Total Revenue],
    DATESINPERIOD(dim_date[full_date], LASTDATE(dim_date[full_date]), -7, DAY)
)
```

### Payment Method — 100% Stacked Bar

- **Type:** 100% stacked bar by month
- **Series:** Each payment method as a segment
- **Colors:** COD `#7F77DD`, Easypaisa `#1D9E75`, JazzCash `#185FA5`, Card `#EF9F27`, Bank `#D85A30`
- **Goal:** Show if digital payments are growing share over time

### Seasonality Index Column Chart

- **Type:** Clustered column
- **X:** Month name (Jan–Dec, aggregated across both years)
- **Y:** Seasonality index (month avg / grand avg × 100)
- **Reference line:** 100 (baseline)
- **Color conditional:** > 150 → `#1D9E75`, 100–150 → `#185FA5`, < 100 → `#888780`
- **Data labels:** Show index value on each bar

### Pakistan Map Visual

- **Type:** Filled map or Azure Maps visual (Power BI)
- **Location:** `dim_region[city]`
- **Bubble size:** `[Total Revenue]`
- **Bubble color:** `[Profit Margin %]` color scale
- **Tooltip:** City, Revenue, Orders, Return Rate, Top Category

---

## PAGE 3: Product Analytics

**Narrative:** "What sells, what profits, what discounts work?"
**Audience:** Category Manager, Merchandising Team

### Layout Structure

```
┌──────────────────────────────────────────────────────┐
│  Top SKU Revenue | Highest Margin | Most Units Sold  │
├──────────────────────────────────────────────────────┤
│  Top 10 Products by Revenue — Horizontal Bar         │
│  with Profit Margin % as data label color            │
├────────────────────┬─────────────────────────────────┤
│  Brand Performance │  Category Profitability Matrix  │
│  Clustered Bar     │  Scatter: Revenue vs Margin     │
│  (Rev + Margin %)  │  Bubble size = Units Sold       │
├────────────────────┼─────────────────────────────────┤
│  Discount Impact   │  Return Rate by Category        │
│  Band Analysis     │  Column Chart                   │
└────────────────────┴─────────────────────────────────┘
```

### Category Profitability Matrix (Scatter)

- **Type:** Scatter chart
- **X-axis:** `[Total Revenue]` (log scale)
- **Y-axis:** `[Profit Margin %]`
- **Bubble size:** `[Units Sold]`
- **Color:** One color per category
- **Quadrant lines:** Median Revenue (vertical), Median Margin (horizontal)
- **Labels:** Category name on each bubble
- **Interpretation guide in tooltip:**
  - Top-right → "Star" (high revenue, high margin)
  - Top-left → "Niche" (low revenue, high margin — grow this)
  - Bottom-right → "Volume play" (high revenue, low margin — protect)
  - Bottom-left → "Review" (low revenue, low margin — rationalize)

### Discount Impact Analysis

**DAX — Discount band classification:**
```dax
Discount Band =
SWITCH(
    TRUE(),
    DIVIDE(order_items[discount], products[selling_price]) = 0, "No Discount",
    DIVIDE(order_items[discount], products[selling_price]) < 0.05, "< 5%",
    DIVIDE(order_items[discount], products[selling_price]) < 0.15, "5–15%",
    "> 15%"
)
```

- **Type:** Grouped bar — Revenue, Profit, Margin% by discount band
- **Key insight annotation:** "Margin drops 11 pp when discount exceeds 15%"

---

## PAGE 4: Customer Analytics

**Narrative:** "Who are our best customers and how do we keep them?"
**Audience:** Marketing Team, CRM Manager

### Layout Structure

```
┌──────────────────────────────────────────────────────┐
│  Total Customers | Repeat Rate | Avg CLV | Champion% │
├──────────────────────────────────────────────────────┤
│  Customer Lifetime Value — Bar (Top 20 customers)    │
│  Colored by Segment: Champion / Loyal / Standard     │
├────────────────────┬─────────────────────────────────┤
│  RFM Segmentation  │  New vs Returning Customers     │
│  Treemap by segment│  Trend by month (line chart)    │
│  sized by Revenue  │                                 │
├────────────────────┼─────────────────────────────────┤
│  Geographic CLV    │  Pareto Chart                   │
│  Map: city bubbles │  Top X% customers → Y% revenue  │
│  sized by CLV      │  Cumulative line chart           │
└────────────────────┴─────────────────────────────────┘
```

### Customer Lifetime Value Bar (Top 20)

- **Type:** Horizontal bar sorted by `[Lifetime Revenue]`
- **Color:** `#EF9F27` = Champion, `#1D9E75` = Loyal, `#185FA5` = Standard
- **Data label:** PKR value + segment tag
- **Drill-through:** Click customer → Customer Detail page showing all orders

### Pareto Chart

- **Type:** Combo — Bars (individual customer revenue) + Line (cumulative %)
- **X:** Customer rank (1 = highest CLV)
- **Y1 bar:** `[Lifetime Revenue]`
- **Y2 line:** `[Cumulative Revenue %]`
- **Reference lines:** 20% of customers (vertical), 60% of revenue (horizontal)
- **Annotation:** "Top 20% of customers = 60% of revenue"

### RFM Segment Definitions (for Calculated Column)

```dax
Customer Segment =
VAR freq = [Order Frequency]
VAR mon  = [Lifetime Revenue]
VAR rec  = [Days Since Last Order]
RETURN
SWITCH(
    TRUE(),
    mon >= 500000 && freq >= 5,             "Champion",
    mon >= 200000 && rec <= 90,             "Loyal",
    rec <= 60,                              "Recent",
    freq = 1 && rec > 180,                  "At Risk",
    "Standard"
)
```

---

## Tooltip Design (All Pages)

Every visual should have a custom tooltip with:
- **Header:** Entity name (product/city/customer/month)
- **Row 1:** Revenue — formatted as `PKR X.XM`
- **Row 2:** Profit + Margin %
- **Row 3:** Orders count
- **Row 4:** Context-specific (return rate / units / days since order)
- **Divider**
- **Footer:** "Click to drill through →" (if drill-through enabled)

---

## Tableau-Specific Implementation Notes

### Calculated Fields (Tableau equivalents)

```tableau
// Profit Margin
SUM([Profit]) / SUM([Total Amount])

// Return Rate
COUNTD(IF [Order Status] = 'returned' THEN [Order Id] END)
/ COUNTD([Order Id])

// Rolling 7-day Revenue
WINDOW_SUM(SUM([Total Amount]), -6, 0)

// Customer Segment
IF SUM([Total Amount]) >= 500000 AND COUNTD([Order Id]) >= 5 THEN 'Champion'
ELSEIF SUM([Total Amount]) >= 200000 THEN 'Loyal'
ELSE 'Standard'
END
```

### Dashboard Actions

| Action | Source | Target | Type |
|---|---|---|---|
| City click → filter products | City bar | Product page | Filter action |
| Category click → brand drill | Category treemap | Brand chart | Filter action |
| Customer click → order detail | CLV chart | Order table | Highlight + filter |
| Month click → daily view | Monthly bar | Daily area chart | Filter action |

---

## Performance Optimization Notes

For datasets scaling to 1M+ rows:

1. **Extract data** to Tableau `.hyper` / Power BI `.pbix` import mode — avoid live DirectQuery for heavy aggregations
2. **Pre-aggregate** `vw_monthly_revenue` and `vw_product_performance` views in PostgreSQL — dashboards query views, not raw tables
3. **Incremental refresh** on `fact_sales` — only load `order_date >= last_refresh_date`
4. **Composite model** (Power BI): fact_sales in Import mode, dim tables in DirectQuery for real-time customer lookups
5. **Index usage:** All filter fields (`order_date`, `customer_id`, `city`, `payment_method`) are indexed — ensure query plans use index seeks not scans
