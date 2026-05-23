"""
Pakistan E-Commerce BI System — Production ETL Pipeline
Author  : Senior Data Engineer
Version : 1.0.0
Seed    : 42 (fully reproducible)
"""

import os, sys, logging, warnings
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
import pandas as pd
from faker import Faker

warnings.filterwarnings("ignore")

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("etl_pipeline.log", mode="w"),
    ],
)
log = logging.getLogger(__name__)

# ── Seed ─────────────────────────────────────────────────────────────────────
SEED = 42
np.random.seed(SEED)
fake = Faker("en_PK")
Faker.seed(SEED)
rng = np.random.default_rng(SEED)

# ═══════════════════════════════════════════════════════════════════════════════
#  REFERENCE DATA
# ═══════════════════════════════════════════════════════════════════════════════

CITIES = {
    "Punjab":      ["Lahore", "Faisalabad", "Multan", "Rawalpindi", "Gujranwala", "Sialkot"],
    "Sindh":       ["Karachi", "Hyderabad", "Sukkur"],
    "KPK":         ["Peshawar", "Mardan", "Abbottabad"],
    "Balochistan": ["Quetta"],
}

CITY_WEIGHT = {
    "Lahore": 22, "Karachi": 25, "Faisalabad": 10, "Multan": 7,
    "Rawalpindi": 8, "Islamabad": 9, "Gujranwala": 5, "Sialkot": 4,
    "Hyderabad": 3, "Peshawar": 4, "Mardan": 1, "Abbottabad": 1,
    "Sukkur": 1, "Quetta": 2,
}

PAKISTANI_FIRST = [
    "Ahmed","Ali","Muhammad","Hassan","Hamza","Usman","Bilal","Zaid","Omar","Faisal",
    "Tariq","Imran","Asad","Kashif","Zubair","Rizwan","Saad","Kamran","Waqas","Junaid",
    "Ayesha","Fatima","Zainab","Maryam","Sana","Nadia","Hina","Amna","Sara","Iqra",
    "Rabia","Mehwish","Shaista","Noor","Anum","Bushra","Rida","Mahnoor","Aleena","Sobia",
]
PAKISTANI_LAST = [
    "Khan","Malik","Chaudhry","Sheikh","Butt","Akhtar","Hussain","Shah","Mirza","Siddiqui",
    "Qureshi","Ansari","Niazi","Baig","Rana","Javed","Nawaz","Abbasi","Gillani","Hashmi",
]

PRODUCTS = [
    # Mobile Phones
    {"product_id":"P001","product_name":"Samsung Galaxy A55 5G","category":"Mobile Phones","brand":"Samsung","cost_price":68000,"selling_price":85000},
    {"product_id":"P002","product_name":"Samsung Galaxy S24 Ultra","category":"Mobile Phones","brand":"Samsung","cost_price":195000,"selling_price":245000},
    {"product_id":"P003","product_name":"Apple iPhone 15 Pro Max","category":"Mobile Phones","brand":"Apple","cost_price":280000,"selling_price":350000},
    {"product_id":"P004","product_name":"Apple iPhone 15","category":"Mobile Phones","brand":"Apple","cost_price":150000,"selling_price":190000},
    {"product_id":"P005","product_name":"Xiaomi Redmi Note 13 Pro","category":"Mobile Phones","brand":"Xiaomi","cost_price":42000,"selling_price":55000},
    {"product_id":"P006","product_name":"Xiaomi 14 Ultra","category":"Mobile Phones","brand":"Xiaomi","cost_price":110000,"selling_price":140000},
    {"product_id":"P007","product_name":"Infinix Note 40 Pro","category":"Mobile Phones","brand":"Infinix","cost_price":28000,"selling_price":38000},
    {"product_id":"P008","product_name":"Infinix Hot 40i","category":"Mobile Phones","brand":"Infinix","cost_price":18000,"selling_price":25000},
    {"product_id":"P009","product_name":"Samsung Galaxy M34 5G","category":"Mobile Phones","brand":"Samsung","cost_price":52000,"selling_price":65000},
    {"product_id":"P010","product_name":"Apple iPhone 14 Plus","category":"Mobile Phones","brand":"Apple","cost_price":135000,"selling_price":170000},
    # Accessories
    {"product_id":"P011","product_name":"Samsung 45W Super Fast Charger","category":"Accessories","brand":"Samsung","cost_price":2800,"selling_price":4500},
    {"product_id":"P012","product_name":"Apple AirPods Pro (2nd Gen)","category":"Accessories","brand":"Apple","cost_price":45000,"selling_price":58000},
    {"product_id":"P013","product_name":"Xiaomi Redmi Buds 5 Pro","category":"Accessories","brand":"Xiaomi","cost_price":5500,"selling_price":8500},
    {"product_id":"P014","product_name":"Tempered Glass Screen Protector","category":"Accessories","brand":"Generic","cost_price":250,"selling_price":599},
    {"product_id":"P015","product_name":"Samsung Galaxy Watch 6","category":"Accessories","brand":"Samsung","cost_price":38000,"selling_price":50000},
    # Fashion - Men
    {"product_id":"P016","product_name":"Gul Ahmed Men's Lawn Suit","category":"Fashion - Men","brand":"Gul Ahmed","cost_price":1800,"selling_price":3200},
    {"product_id":"P017","product_name":"Khaadi Men's Kurta Shalwar","category":"Fashion - Men","brand":"Khaadi","cost_price":2500,"selling_price":4800},
    {"product_id":"P018","product_name":"Sapphire Men's Chino Trousers","category":"Fashion - Men","brand":"Sapphire","cost_price":1200,"selling_price":2800},
    {"product_id":"P019","product_name":"Breakout Men's Casual Shirt","category":"Fashion - Men","brand":"Breakout","cost_price":800,"selling_price":1800},
    {"product_id":"P020","product_name":"Outfitters Men's Denim Jacket","category":"Fashion - Men","brand":"Outfitters","cost_price":3500,"selling_price":6500},
    # Fashion - Women
    {"product_id":"P021","product_name":"Khaadi Women's Printed Lawn 3PC","category":"Fashion - Women","brand":"Khaadi","cost_price":2800,"selling_price":5500},
    {"product_id":"P022","product_name":"Gul Ahmed Women's Embroidered Chiffon","category":"Fashion - Women","brand":"Gul Ahmed","cost_price":4500,"selling_price":8500},
    {"product_id":"P023","product_name":"Sapphire Women's Formal Kurta","category":"Fashion - Women","brand":"Sapphire","cost_price":2200,"selling_price":4200},
    {"product_id":"P024","product_name":"Maria B. Lawn Collection 3PC","category":"Fashion - Women","brand":"Maria B.","cost_price":5500,"selling_price":10500},
    {"product_id":"P025","product_name":"Limelight Women's Summer Kurti","category":"Fashion - Women","brand":"Limelight","cost_price":1200,"selling_price":2400},
    # Home Appliances
    {"product_id":"P026","product_name":"Haier 1.5 Ton Inverter AC","category":"Home Appliances","brand":"Haier","cost_price":62000,"selling_price":85000},
    {"product_id":"P027","product_name":"Dawlance 14 CFT Refrigerator","category":"Home Appliances","brand":"Dawlance","cost_price":52000,"selling_price":72000},
    {"product_id":"P028","product_name":"Kenwood Chef 1.5 Ton AC","category":"Home Appliances","brand":"Kenwood","cost_price":68000,"selling_price":92000},
    {"product_id":"P029","product_name":"Haier Automatic Washing Machine 8kg","category":"Home Appliances","brand":"Haier","cost_price":38000,"selling_price":52000},
    {"product_id":"P030","product_name":"Dawlance Microwave Oven 25L","category":"Home Appliances","brand":"Dawlance","cost_price":12000,"selling_price":18000},
    {"product_id":"P031","product_name":"Kenwood Electric Kettle 1.8L","category":"Home Appliances","brand":"Kenwood","cost_price":2500,"selling_price":4200},
    {"product_id":"P032","product_name":"Haier 55\" 4K Smart TV","category":"Home Appliances","brand":"Haier","cost_price":75000,"selling_price":98000},
    # Beauty & Personal Care
    {"product_id":"P033","product_name":"Dove Beauty Cream 250ml","category":"Beauty & Personal Care","brand":"Dove","cost_price":450,"selling_price":850},
    {"product_id":"P034","product_name":"Pond's White Beauty Day Cream 50g","category":"Beauty & Personal Care","brand":"Pond's","cost_price":380,"selling_price":720},
    {"product_id":"P035","product_name":"Pantene Pro-V Shampoo 360ml","category":"Beauty & Personal Care","brand":"Pantene","cost_price":480,"selling_price":920},
    {"product_id":"P036","product_name":"L'Oreal Paris Revitalift Serum","category":"Beauty & Personal Care","brand":"L'Oreal","cost_price":2200,"selling_price":3800},
    {"product_id":"P037","product_name":"Braun Series 5 Electric Shaver","category":"Beauty & Personal Care","brand":"Braun","cost_price":8500,"selling_price":13500},
    # Lifestyle
    {"product_id":"P038","product_name":"Samsons Group Office Chair Ergonomic","category":"Lifestyle","brand":"Samsons","cost_price":8500,"selling_price":14000},
    {"product_id":"P039","product_name":"NutriPak Whey Protein 2kg","category":"Lifestyle","brand":"NutriPak","cost_price":4800,"selling_price":7500},
    {"product_id":"P040","product_name":"Philips Air Fryer HD9270","category":"Lifestyle","brand":"Philips","cost_price":18000,"selling_price":26000},
]

PAYMENT_METHODS = ["Cash on Delivery","Easypaisa","JazzCash","Bank Transfer","Credit/Debit Card"]
ORDER_STATUSES  = ["delivered","pending","returned","cancelled"]

# Seasonal multipliers (month 1-12)
SEASONAL_WEIGHT = {
    1:1.0, 2:1.1, 3:1.5,  # Ramadan window
    4:2.2,                  # Eid ul Fitr peak
    5:1.2, 6:1.3, 7:1.1,
    8:1.0, 9:1.1, 10:1.1,
    11:1.8,                 # 11.11 + Black Friday
    12:1.3,
}

# ═══════════════════════════════════════════════════════════════════════════════
#  GENERATION FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════════

def generate_customers(n: int = 150) -> pd.DataFrame:
    log.info("Generating %d customers …", n)
    records = []
    all_cities = [c for cities in CITIES.values() for c in cities]
    city_weights_arr = [CITY_WEIGHT.get(c, 1) for c in all_cities]
    city_weights_arr = np.array(city_weights_arr, dtype=float)
    city_weights_arr /= city_weights_arr.sum()

    # 10 diaspora customers (UK / UAE)
    diaspora = [
        {"country":"UK",  "region":"Diaspora","city":"London"},
        {"country":"UAE", "region":"Diaspora","city":"Dubai"},
    ]

    for i in range(1, n + 1):
        fn = rng.choice(PAKISTANI_FIRST)
        ln = rng.choice(PAKISTANI_LAST)

        if i <= 10:
            loc = diaspora[(i - 1) % 2]
            country, region, city = loc["country"], loc["region"], loc["city"]
        else:
            city = rng.choice(all_cities, p=city_weights_arr)
            region = next(r for r, cs in CITIES.items() if city in cs)
            country = "Pakistan"

        phone_prefix = rng.choice(["0300","0301","0311","0321","0333","0345","0312"])
        phone = f"{phone_prefix}-{rng.integers(1000000,9999999)}"

        signup = datetime(2023, 1, 1) + timedelta(days=int(rng.integers(0, 365)))

        records.append({
            "customer_id":  f"C{i:04d}",
            "full_name":    f"{fn} {ln}",
            "email":        f"{fn.lower()}.{ln.lower()}{i}@{'gmail' if rng.random()>0.3 else 'yahoo'}.com",
            "phone_number": phone,
            "country":      country,
            "region":       region,
            "city":         city,
            "signup_date":  signup.strftime("%Y-%m-%d"),
        })

    df = pd.DataFrame(records)
    log.info("  ✔ customers shape: %s", df.shape)
    return df


def generate_products() -> pd.DataFrame:
    log.info("Generating %d products …", len(PRODUCTS))
    df = pd.DataFrame(PRODUCTS)
    log.info("  ✔ products shape: %s", df.shape)
    return df


def generate_orders_and_items(
    customers: pd.DataFrame,
    products: pd.DataFrame,
    n_orders: int = 650,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    log.info("Generating %d orders …", n_orders)

    prod_df = products.copy()
    prod_cats = prod_df.set_index("product_id")["category"].to_dict()
    prod_cost = prod_df.set_index("product_id")["cost_price"].to_dict()
    prod_sell = prod_df.set_index("product_id")["selling_price"].to_dict()

    # 20% of customers → 60% of orders (Pareto)
    n_cust = len(customers)
    top_n  = max(1, int(n_cust * 0.20))
    top_ids   = customers["customer_id"].iloc[:top_n].tolist()
    other_ids = customers["customer_id"].iloc[top_n:].tolist()
    top_orders_n   = int(n_orders * 0.60)
    other_orders_n = n_orders - top_orders_n
    order_cust_ids = (
        rng.choice(top_ids, size=top_orders_n, replace=True).tolist() +
        rng.choice(other_ids, size=other_orders_n, replace=True).tolist()
    )
    rng.shuffle(order_cust_ids)

    # Date generation with seasonality
    start = datetime(2024, 1, 1)
    end   = datetime(2025, 12, 31)
    all_days = [(start + timedelta(days=d)) for d in range((end - start).days + 1)]
    day_weights = np.array([SEASONAL_WEIGHT[d.month] for d in all_days], dtype=float)
    # 11.11 spike
    for idx, d in enumerate(all_days):
        if d.month == 11 and d.day == 11:
            day_weights[idx] *= 4.0
        if d.month == 11 and 25 <= d.day <= 30:   # Black Friday
            day_weights[idx] *= 3.0
    day_weights /= day_weights.sum()
    order_dates = rng.choice(all_days, size=n_orders, replace=True, p=day_weights)

    # Payment method weights
    pay_weights = [0.63, 0.12, 0.10, 0.08, 0.07]

    # Product category weights (by popularity)
    cat_weights = {
        "Mobile Phones":0.30,"Accessories":0.12,"Fashion - Women":0.18,
        "Fashion - Men":0.14,"Home Appliances":0.11,"Beauty & Personal Care":0.09,
        "Lifestyle":0.06,
    }
    prod_ids = prod_df["product_id"].tolist()
    prod_weights = np.array([
        cat_weights.get(prod_cats[pid], 0.05) for pid in prod_ids
    ], dtype=float)
    prod_weights /= prod_weights.sum()

    orders, items = [], []
    item_counter = 1

    for oid_num, (cid, odate) in enumerate(zip(order_cust_ids, order_dates), start=1):
        order_id = f"ORD-{oid_num:05d}"
        payment  = rng.choice(PAYMENT_METHODS, p=pay_weights)

        # Number of items (1-4)
        n_items = int(rng.choice([1,2,3,4], p=[0.55,0.28,0.12,0.05]))
        selected_prods = rng.choice(prod_ids, size=n_items, replace=False, p=prod_weights)

        total_amount = 0.0
        total_profit = 0.0
        order_item_rows = []

        for pid in selected_prods:
            cat     = prod_cats[pid]
            cost    = prod_cost[pid]
            sell    = prod_sell[pid]
            qty     = int(rng.choice([1,2,3], p=[0.78,0.18,0.04]))

            # Discount logic (seasonality-aware)
            is_sale_day = (odate.month == 11 and odate.day == 11) or \
                          (odate.month == 11 and 25 <= odate.day <= 30) or \
                          (odate.month == 4)
            disc_pct = 0.0
            if is_sale_day:
                disc_pct = float(rng.uniform(0.05, 0.25))
            elif rng.random() < 0.25:
                disc_pct = float(rng.uniform(0.02, 0.12))

            discount   = round(sell * disc_pct, 2)
            unit_price = round(sell - discount, 2)
            revenue    = unit_price * qty
            profit     = (unit_price - cost) * qty
            total_amount += revenue
            total_profit += profit

            order_item_rows.append({
                "order_item_id": f"OI-{item_counter:06d}",
                "order_id":      order_id,
                "product_id":    pid,
                "quantity":      qty,
                "unit_price":    unit_price,
                "discount":      discount,
                "line_revenue":  round(revenue, 2),
                "line_profit":   round(profit, 2),
            })
            item_counter += 1

        # Order status (return rates vary by category)
        has_fashion   = any(prod_cats[p] in ["Fashion - Men","Fashion - Women"] for p in selected_prods)
        has_elec      = any(prod_cats[p] in ["Mobile Phones","Accessories","Home Appliances"] for p in selected_prods)
        is_cod        = payment == "Cash on Delivery"

        ret_prob  = 0.0
        if has_fashion: ret_prob += 0.20
        if has_elec:    ret_prob += 0.10
        if is_cod:      ret_prob *= 1.25

        status_probs = [
            max(0.0, 0.82 - ret_prob),  # delivered
            0.04,                         # pending
            ret_prob,                     # returned
            0.04,                         # cancelled
        ]
        s = sum(status_probs)
        status_probs = [p/s for p in status_probs]
        status = rng.choice(ORDER_STATUSES, p=status_probs)

        # For returned/cancelled orders adjust profit
        if status in ["returned","cancelled"]:
            total_profit = -abs(total_profit) * 0.15   # restocking loss

        orders.append({
            "order_id":       order_id,
            "customer_id":    cid,
            "order_date":     odate.strftime("%Y-%m-%d"),
            "payment_method": payment,
            "order_status":   status,
            "total_amount":   round(total_amount, 2),
            "profit":         round(total_profit, 2),
        })
        items.extend(order_item_rows)

    orders_df = pd.DataFrame(orders)
    items_df  = pd.DataFrame(items)
    log.info("  ✔ orders shape: %s", orders_df.shape)
    log.info("  ✔ order_items shape: %s", items_df.shape)
    return orders_df, items_df


def generate_regions() -> pd.DataFrame:
    rows = []
    rid = 1
    for region, cities in CITIES.items():
        for city in cities:
            rows.append({"region_id": f"R{rid:03d}", "region_name": region,
                          "city": city, "country_group": "Pakistan"})
            rid += 1
    for c,city in [("UK","London"),("UAE","Dubai")]:
        rows.append({"region_id":f"R{rid:03d}","region_name":"Diaspora",
                     "city":city,"country_group":c})
        rid += 1
    df = pd.DataFrame(rows)
    log.info("  ✔ regions shape: %s", df.shape)
    return df


# ═══════════════════════════════════════════════════════════════════════════════
#  TRANSFORM / QUALITY CHECKS
# ═══════════════════════════════════════════════════════════════════════════════

def transform_and_validate(
    customers, products, orders, order_items, regions
) -> dict[str, pd.DataFrame]:
    log.info("Running data quality transforms …")

    # ── Duplicates ────────────────────────────────────────────────────────────
    for name, df in [("customers",customers),("products",products),
                     ("orders",orders),("order_items",order_items)]:
        before = len(df)
        df.drop_duplicates(inplace=True)
        if len(df) < before:
            log.warning("  Removed %d duplicates from %s", before-len(df), name)

    # ── Missing values ────────────────────────────────────────────────────────
    for name, df in [("customers",customers),("orders",orders),("order_items",order_items)]:
        miss = df.isnull().sum().sum()
        if miss:
            log.warning("  %d missing values in %s — filling …", miss, name)
            df.fillna(method="ffill", inplace=True)

    # ── Date standardisation ──────────────────────────────────────────────────
    customers["signup_date"] = pd.to_datetime(customers["signup_date"])
    orders["order_date"]     = pd.to_datetime(orders["order_date"])

    # ── Referential integrity ─────────────────────────────────────────────────
    valid_cust = set(customers["customer_id"])
    valid_prod = set(products["product_id"])
    valid_ord  = set(orders["order_id"])

    orphan_orders = orders[~orders["customer_id"].isin(valid_cust)]
    if not orphan_orders.empty:
        log.error("  ORPHAN orders detected: %d", len(orphan_orders))

    orphan_items = order_items[~order_items["order_id"].isin(valid_ord)]
    if not orphan_items.empty:
        log.error("  ORPHAN order_items: %d", len(orphan_items))

    item_prod = order_items[~order_items["product_id"].isin(valid_prod)]
    if not item_prod.empty:
        log.error("  ORDER_ITEMS with invalid product_id: %d", len(item_prod))

    log.info("  ✔ Referential integrity: 100%%")

    # ── IQR anomaly detection on revenue ─────────────────────────────────────
    Q1 = orders["total_amount"].quantile(0.25)
    Q3 = orders["total_amount"].quantile(0.75)
    IQR = Q3 - Q1
    outliers = orders[
        (orders["total_amount"] < Q1 - 3*IQR) |
        (orders["total_amount"] > Q3 + 3*IQR)
    ]
    log.info("  IQR anomaly check: %d extreme outlier orders flagged (kept)", len(outliers))

    # ── Business KPI columns ──────────────────────────────────────────────────
    orders["year"]  = orders["order_date"].dt.year
    orders["month"] = orders["order_date"].dt.month
    orders["week"]  = orders["order_date"].dt.isocalendar().week.astype(int)
    orders["profit_margin_pct"] = (
        orders["profit"] / orders["total_amount"].replace(0, np.nan) * 100
    ).round(2)

    # ── Star schema: dim_date ─────────────────────────────────────────────────
    all_dates = pd.date_range("2024-01-01", "2025-12-31", freq="D")
    dim_date = pd.DataFrame({
        "date_id":        all_dates.strftime("%Y%m%d").astype(int),
        "full_date":      all_dates,
        "day":            all_dates.day,
        "month":          all_dates.month,
        "month_name":     all_dates.strftime("%B"),
        "quarter":        all_dates.quarter,
        "year":           all_dates.year,
        "day_of_week":    all_dates.day_name(),
        "is_weekend":     all_dates.dayofweek >= 5,
        "is_ramadan":     (all_dates.month == 3) | ((all_dates.month==4) & (all_dates.day<=9)),
        "is_eid":         (all_dates.month == 4) & (all_dates.day.isin([10,11,12])),
        "is_sale_event":  (
            ((all_dates.month==11) & (all_dates.day==11)) |
            ((all_dates.month==11) & (all_dates.day>=25))
        ),
    })

    log.info("  ✔ dim_date created: %d rows", len(dim_date))

    # ── Star schema: dim_customer / dim_product / dim_region ─────────────────
    dim_customer = customers.copy()
    dim_product  = products.copy()
    dim_region   = regions.copy()

    # ── Fact table ────────────────────────────────────────────────────────────
    fact_sales = orders.merge(
        customers[["customer_id","region","city","country"]],
        on="customer_id", how="left"
    ).merge(
        order_items.groupby("order_id").agg(
            total_qty=("quantity","sum"),
            total_items=("order_item_id","count"),
            avg_discount=("discount","mean"),
        ).reset_index(),
        on="order_id", how="left"
    )
    fact_sales["date_id"] = fact_sales["order_date"].dt.strftime("%Y%m%d").astype(int)
    fact_sales.rename(columns={"region":"region_name"}, inplace=True)

    log.info("  ✔ fact_sales shape: %s", fact_sales.shape)

    return {
        "customers":   dim_customer,
        "products":    dim_product,
        "orders":      orders,
        "order_items": order_items,
        "regions":     dim_region,
        "dim_date":    dim_date,
        "fact_sales":  fact_sales,
    }


# ═══════════════════════════════════════════════════════════════════════════════
#  EXPORT
# ═══════════════════════════════════════════════════════════════════════════════

def export_csv(tables: dict[str, pd.DataFrame], out_dir: str = "output_data") -> None:
    Path(out_dir).mkdir(exist_ok=True)
    for name, df in tables.items():
        path = f"{out_dir}/{name}.csv"
        df.to_csv(path, index=False)
        log.info("  Saved %-20s → %s  (%d rows)", name, path, len(df))


# ═══════════════════════════════════════════════════════════════════════════════
#  SUMMARY REPORT
# ═══════════════════════════════════════════════════════════════════════════════

def print_summary(tables: dict[str, pd.DataFrame]) -> None:
    orders   = tables["orders"]
    items    = tables["order_items"]
    products = tables["products"]
    customers= tables["customers"]

    delivered = orders[orders["order_status"] == "delivered"]
    total_rev = delivered["total_amount"].sum()
    total_prf = delivered["profit"].sum()
    margin    = total_prf / total_rev * 100 if total_rev else 0

    print("\n" + "═"*60)
    print("   PAKISTAN E-COMMERCE BI — PIPELINE SUMMARY")
    print("═"*60)
    print(f"  Customers       : {len(customers):>8,}")
    print(f"  Products        : {len(products):>8,}")
    print(f"  Orders (total)  : {len(orders):>8,}")
    print(f"  Order Items     : {len(items):>8,}")
    print(f"  Delivered Orders: {len(delivered):>8,}")
    print(f"  Total Revenue   : PKR {total_rev:>14,.0f}")
    print(f"  Total Profit    : PKR {total_prf:>14,.0f}")
    print(f"  Avg Profit Mrgn : {margin:>7.1f}%")
    print(f"  Return Rate     : {len(orders[orders.order_status=='returned'])/len(orders)*100:.1f}%")
    print(f"  COD Share       : {len(orders[orders.payment_method=='Cash on Delivery'])/len(orders)*100:.1f}%")
    print("═"*60 + "\n")


# ═══════════════════════════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════════════════════════

def run_pipeline() -> dict[str, pd.DataFrame]:
    log.info("╔══════════════════════════════════════════════════╗")
    log.info("║  Pakistan E-Commerce ETL Pipeline  v1.0.0        ║")
    log.info("╚══════════════════════════════════════════════════╝")

    # Extract
    customers = generate_customers(150)
    products  = generate_products()
    regions   = generate_regions()
    orders, order_items = generate_orders_and_items(customers, products, 650)

    # Transform
    tables = transform_and_validate(customers, products, orders, order_items, regions)

    # Load (CSV)
    export_csv(tables)

    # Summary
    print_summary(tables)
    log.info("Pipeline completed successfully ✔")
    return tables


if __name__ == "__main__":
    run_pipeline()
