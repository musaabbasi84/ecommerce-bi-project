"""
Pakistan E-Commerce BI System — Streamlit Dashboard
Author  : Senior Data Engineer
Run     : streamlit run streamlit_dashboard.py
Requires: streamlit, pandas, plotly, sqlalchemy (pip install -r requirements_streamlit.txt)
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path
import logging

# ── Page config (must be first Streamlit call) ────────────────────────────────
st.set_page_config(
    page_title="PK E-Commerce BI",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

log = logging.getLogger(__name__)

# ── Theme constants ────────────────────────────────────────────────────────────
CLR = {
    "teal":   "#1D9E75",
    "blue":   "#185FA5",
    "amber":  "#EF9F27",
    "coral":  "#D85A30",
    "purple": "#7F77DD",
    "pink":   "#D4537E",
    "gray":   "#888780",
    "light":  "#F1EFE8",
}
CATEGORY_COLORS = {
    "Mobile Phones":         CLR["teal"],
    "Home Appliances":       CLR["blue"],
    "Accessories":           CLR["amber"],
    "Fashion - Women":       CLR["pink"],
    "Fashion - Men":         CLR["coral"],
    "Lifestyle":             CLR["purple"],
    "Beauty & Personal Care":CLR["gray"],
}

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
    .metric-card {
        background: #f8f9fa; border-radius: 10px; padding: 1rem 1.2rem;
        border-left: 4px solid #1D9E75; margin-bottom: 0.5rem;
    }
    .metric-val  { font-size: 1.6rem; font-weight: 700; color: #2C2C2A; margin: 0; }
    .metric-label{ font-size: 0.75rem; color: #888780; margin: 0 0 4px; letter-spacing:.04em; text-transform:uppercase; }
    .metric-delta{ font-size: 0.75rem; margin-top: 4px; }
    .section-header {
        font-size: 0.8rem; font-weight: 600; color: #888780;
        letter-spacing: .06em; text-transform: uppercase;
        margin: 1.5rem 0 0.8rem; border-bottom: 1px solid #e9ecef; padding-bottom: 4px;
    }
    .insight-box {
        background: #e8f5f0; border-left: 3px solid #1D9E75;
        padding: 0.8rem 1rem; border-radius: 6px; margin: 0.5rem 0;
        font-size: 0.85rem; color: #0f4f35;
    }
    div[data-testid="metric-container"] > div { background: #f8f9fa; border-radius: 8px; padding: 12px; }
</style>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  DATA LOADING
# ═══════════════════════════════════════════════════════════════════════════════

DATA_DIR = Path("output_data")

@st.cache_data(ttl=3600, show_spinner="Loading data…")
def load_all_data() -> dict[str, pd.DataFrame]:
    """Load all CSV exports from the ETL pipeline."""
    tables = {}
    for name in ["customers", "products", "orders", "order_items", "regions", "dim_date", "fact_sales"]:
        path = DATA_DIR / f"{name}.csv"
        if not path.exists():
            st.error(f"Missing file: {path}. Run `python etl_pipeline.py` first.")
            st.stop()
        tables[name] = pd.read_csv(path)

    # Parse dates
    tables["orders"]["order_date"]      = pd.to_datetime(tables["orders"]["order_date"])
    tables["customers"]["signup_date"]  = pd.to_datetime(tables["customers"]["signup_date"])
    tables["dim_date"]["full_date"]     = pd.to_datetime(tables["dim_date"]["full_date"])
    tables["fact_sales"]["order_date"]  = pd.to_datetime(tables["fact_sales"]["order_date"])
    return tables


def enrich(tables: dict) -> dict:
    """Join fact + dims for analytics layer."""
    orders    = tables["orders"].copy()
    items     = tables["order_items"].copy()
    customers = tables["customers"].copy()
    products  = tables["products"].copy()

    # Items enriched
    items_rich = items.merge(products[["product_id","product_name","category","brand","cost_price"]], on="product_id", how="left")
    items_rich = items_rich.merge(orders[["order_id","order_date","customer_id","order_status","payment_method"]], on="order_id", how="left")
    items_rich = items_rich.merge(customers[["customer_id","city","region","country"]], on="customer_id", how="left")

    tables["items_rich"] = items_rich

    # Delivered-only master
    delivered_orders = orders[orders["order_status"] == "delivered"].copy()
    delivered_orders = delivered_orders.merge(
        customers[["customer_id","city","region","country"]], on="customer_id", how="left"
    )
    tables["delivered"] = delivered_orders
    return tables


# ═══════════════════════════════════════════════════════════════════════════════
#  SIDEBAR FILTERS
# ═══════════════════════════════════════════════════════════════════════════════

def render_sidebar(tables: dict) -> dict:
    orders    = tables["orders"]
    customers = tables["customers"]
    products  = tables["products"]

    st.sidebar.image("https://img.icons8.com/color/48/pakistan.png", width=36)
    st.sidebar.title("PK E-Commerce BI")
    st.sidebar.caption("Jan 2024 – Dec 2025 · Seed 42")
    st.sidebar.divider()

    # Date range
    min_date = orders["order_date"].min().date()
    max_date = orders["order_date"].max().date()
    date_range = st.sidebar.date_input(
        "Date range",
        value=(min_date, max_date),
        min_value=min_date, max_value=max_date,
    )

    # City / Region
    all_cities = sorted(customers["city"].dropna().unique().tolist())
    sel_cities = st.sidebar.multiselect("City", all_cities, default=[])

    all_regions = sorted(customers["region"].dropna().unique().tolist())
    sel_regions = st.sidebar.multiselect("Region", all_regions, default=[])

    # Category / Brand
    all_cats   = sorted(products["category"].unique().tolist())
    sel_cats   = st.sidebar.multiselect("Category", all_cats, default=[])

    all_brands = sorted(products["brand"].unique().tolist())
    sel_brands = st.sidebar.multiselect("Brand", all_brands, default=[])

    # Payment method
    all_pay  = sorted(orders["payment_method"].unique().tolist())
    sel_pay  = st.sidebar.multiselect("Payment Method", all_pay, default=[])

    # Order status
    all_status = orders["order_status"].unique().tolist()
    sel_status = st.sidebar.multiselect("Order Status", all_status, default=["delivered"])

    st.sidebar.divider()
    st.sidebar.caption("Built with Python · Plotly · PostgreSQL")

    return {
        "date_range": date_range,
        "cities":     sel_cities,
        "regions":    sel_regions,
        "categories": sel_cats,
        "brands":     sel_brands,
        "payments":   sel_pay,
        "statuses":   sel_status if sel_status else all_status,
    }


def apply_filters(tables: dict, f: dict) -> dict:
    orders    = tables["orders"].copy()
    items_r   = tables["items_rich"].copy()
    customers = tables["customers"].copy()

    # Date filter
    if len(f["date_range"]) == 2:
        s, e = pd.Timestamp(f["date_range"][0]), pd.Timestamp(f["date_range"][1])
        orders  = orders[(orders["order_date"] >= s) & (orders["order_date"] <= e)]
        items_r = items_r[(items_r["order_date"] >= s) & (items_r["order_date"] <= e)]

    # Status filter
    orders  = orders[orders["order_status"].isin(f["statuses"])]
    items_r = items_r[items_r["order_status"].isin(f["statuses"])]

    # City / Region
    if f["cities"]:
        cust_ids = customers[customers["city"].isin(f["cities"])]["customer_id"]
        orders   = orders[orders["customer_id"].isin(cust_ids)]
        items_r  = items_r[items_r["city"].isin(f["cities"])]

    if f["regions"]:
        cust_ids = customers[customers["region"].isin(f["regions"])]["customer_id"]
        orders   = orders[orders["customer_id"].isin(cust_ids)]
        items_r  = items_r[items_r["region"].isin(f["regions"])]

    # Category / Brand
    if f["categories"]:
        items_r = items_r[items_r["category"].isin(f["categories"])]
    if f["brands"]:
        items_r = items_r[items_r["brand"].isin(f["brands"])]

    # Payment
    if f["payments"]:
        orders  = orders[orders["payment_method"].isin(f["payments"])]
        items_r = items_r[items_r["payment_method"].isin(f["payments"])]

    filtered = dict(tables)
    filtered["orders_f"]    = orders
    filtered["items_f"]     = items_r
    return filtered


# ═══════════════════════════════════════════════════════════════════════════════
#  PLOTLY CHART HELPERS
# ═══════════════════════════════════════════════════════════════════════════════

LAYOUT_DEFAULTS = dict(
    font_family="Inter, sans-serif",
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=10, r=10, t=30, b=10),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
)

def fmt_pkr(val: float) -> str:
    if val >= 1_000_000:
        return f"PKR {val/1_000_000:.1f}M"
    if val >= 1_000:
        return f"PKR {val/1_000:.0f}K"
    return f"PKR {val:.0f}"


# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 1: EXECUTIVE DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════

def page_executive(filtered: dict, tables: dict):
    orders_f = filtered["orders_f"]
    all_ord  = tables["orders"]

    delivered_f = orders_f[orders_f["order_status"] == "delivered"]

    total_rev  = delivered_f["total_amount"].sum()
    total_prf  = delivered_f["profit"].sum()
    margin     = total_prf / total_rev * 100 if total_rev else 0
    n_orders   = len(orders_f)
    ret_rate   = (orders_f["order_status"] == "returned").sum() / max(n_orders, 1) * 100
    cod_share  = (orders_f["payment_method"] == "Cash on Delivery").sum() / max(n_orders, 1) * 100
    n_cust     = delivered_f["customer_id"].nunique()
    aov        = delivered_f["total_amount"].mean() if not delivered_f.empty else 0

    # KPI row
    k1, k2, k3, k4, k5, k6, k7, k8 = st.columns(8)
    metrics = [
        (k1, "Revenue",        fmt_pkr(total_rev),  None),
        (k2, "Profit",         fmt_pkr(total_prf),  None),
        (k3, "Profit Margin",  f"{margin:.1f}%",    None),
        (k4, "Orders",         f"{n_orders:,}",     None),
        (k5, "Return Rate",    f"{ret_rate:.1f}%",  "↑ = bad"),
        (k6, "COD Share",      f"{cod_share:.1f}%", None),
        (k7, "Customers",      f"{n_cust:,}",       None),
        (k8, "Avg Order Value",fmt_pkr(aov),        None),
    ]
    for col, label, val, note in metrics:
        col.metric(label, val, note)

    st.markdown('<p class="section-header">Monthly Revenue & Profit Trend</p>', unsafe_allow_html=True)

    # Monthly trend chart
    orders_c = tables["orders"].copy()
    orders_c["period"] = orders_c["order_date"].dt.to_period("M").dt.to_timestamp()
    monthly = orders_c[orders_c["order_status"] == "delivered"].groupby("period").agg(
        revenue=("total_amount","sum"), profit=("profit","sum"), orders=("order_id","count")
    ).reset_index()

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(
        x=monthly["period"], y=monthly["revenue"]/1e6,
        name="Revenue (M PKR)", marker_color=CLR["teal"], opacity=0.85,
    ), secondary_y=False)
    fig.add_trace(go.Scatter(
        x=monthly["period"], y=monthly["profit"]/1e6,
        name="Profit (M PKR)", line=dict(color=CLR["blue"], width=2.5),
        mode="lines+markers", marker=dict(size=5),
    ), secondary_y=True)
    fig.update_layout(
        **LAYOUT_DEFAULTS, height=300,
        yaxis=dict(title="Revenue (M PKR)", gridcolor="#eeeeee"),
        yaxis2=dict(title="Profit (M PKR)", gridcolor="rgba(0,0,0,0)"),
    )
    st.plotly_chart(fig, use_container_width=True)

    # Row: City + Category
    c1, c2 = st.columns(2)

    with c1:
        st.markdown('<p class="section-header">Revenue by City (Top 10)</p>', unsafe_allow_html=True)
        city_df = delivered_f.merge(
            tables["customers"][["customer_id","city","region"]], on="customer_id", how="left"
        ).groupby(["city","region"]).agg(revenue=("total_amount","sum")).reset_index()
        city_df = city_df.nlargest(10, "revenue")
        city_df["revenue_m"] = city_df["revenue"] / 1e6
        fig2 = px.bar(
            city_df.sort_values("revenue"), x="revenue_m", y="city",
            orientation="h", color="region",
            color_discrete_map={"Sindh":CLR["teal"],"Punjab":CLR["blue"],"Diaspora":CLR["amber"],"KPK":CLR["coral"],"Balochistan":CLR["gray"]},
            labels={"revenue_m":"Revenue (M PKR)","city":""},
            text=city_df.sort_values("revenue")["revenue_m"].apply(lambda v: f"{v:.1f}M"),
        )
        fig2.update_layout(**LAYOUT_DEFAULTS, height=300, showlegend=True)
        fig2.update_traces(textposition="outside")
        st.plotly_chart(fig2, use_container_width=True)

    with c2:
        st.markdown('<p class="section-header">Revenue by Category</p>', unsafe_allow_html=True)
        items_del = filtered["items_f"][filtered["items_f"]["order_status"] == "delivered"]
        cat_df = items_del.groupby("category").agg(revenue=("line_revenue","sum")).reset_index()
        fig3 = px.pie(
            cat_df, values="revenue", names="category",
            color="category", color_discrete_map=CATEGORY_COLORS,
            hole=0.45,
        )
        fig3.update_layout(**LAYOUT_DEFAULTS, height=300)
        fig3.update_traces(textposition="outside", textinfo="label+percent")
        st.plotly_chart(fig3, use_container_width=True)

    # Status donut + payment bar
    c3, c4 = st.columns(2)
    with c3:
        st.markdown('<p class="section-header">Order Status Distribution</p>', unsafe_allow_html=True)
        status_df = tables["orders"]["order_status"].value_counts().reset_index()
        status_df.columns = ["status","count"]
        scol = {"delivered":CLR["teal"],"returned":CLR["coral"],"pending":CLR["amber"],"cancelled":CLR["gray"]}
        fig4 = px.pie(status_df, values="count", names="status", hole=0.5,
                      color="status", color_discrete_map=scol)
        fig4.update_layout(**LAYOUT_DEFAULTS, height=250)
        st.plotly_chart(fig4, use_container_width=True)

    with c4:
        st.markdown('<p class="section-header">Payment Method Share</p>', unsafe_allow_html=True)
        pay_df = tables["orders"].groupby("payment_method").size().reset_index(name="orders")
        fig5 = px.bar(
            pay_df.sort_values("orders"), x="orders", y="payment_method",
            orientation="h", color_discrete_sequence=[CLR["purple"]],
            labels={"orders":"Orders","payment_method":""},
            text="orders",
        )
        fig5.update_layout(**LAYOUT_DEFAULTS, height=250, showlegend=False)
        fig5.update_traces(textposition="outside")
        st.plotly_chart(fig5, use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 2: SALES PERFORMANCE
# ═══════════════════════════════════════════════════════════════════════════════

def page_sales(filtered: dict, tables: dict):
    orders = tables["orders"].copy()

    st.markdown('<p class="section-header">Seasonality: Avg Daily Revenue by Month</p>', unsafe_allow_html=True)
    orders["month"] = orders["order_date"].dt.month
    orders["month_name"] = orders["order_date"].dt.strftime("%b")
    daily_by_month = orders[orders["order_status"]=="delivered"].groupby(
        ["order_date","month","month_name"]
    )["total_amount"].sum().reset_index()
    season = daily_by_month.groupby(["month","month_name"])["total_amount"].mean().reset_index()
    season = season.sort_values("month")
    grand_avg = season["total_amount"].mean()
    season["index"] = (season["total_amount"] / grand_avg * 100).round(1)
    season["color"] = season["index"].apply(
        lambda v: CLR["coral"] if v > 150 else (CLR["teal"] if v > 110 else CLR["gray"])
    )

    fig = go.Figure(go.Bar(
        x=season["month_name"], y=season["index"],
        marker_color=season["color"],
        text=season["index"].apply(lambda v: f"{v:.0f}"),
        textposition="outside",
    ))
    fig.add_hline(y=100, line_dash="dash", line_color=CLR["blue"], annotation_text="Baseline 100")
    fig.update_layout(**LAYOUT_DEFAULTS, height=280,
                      yaxis=dict(title="Seasonality Index", gridcolor="#eeeeee"),
                      xaxis=dict(title=""))
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)

    with c1:
        st.markdown('<p class="section-header">Payment Method vs Return Rate</p>', unsafe_allow_html=True)
        pay_ret = orders.groupby("payment_method").agg(
            total=("order_id","count"),
            returned=("order_status", lambda x: (x=="returned").sum())
        ).reset_index()
        pay_ret["return_rate"] = (pay_ret["returned"] / pay_ret["total"] * 100).round(1)
        pay_ret = pay_ret.sort_values("return_rate", ascending=True)
        fig2 = px.bar(
            pay_ret, x="return_rate", y="payment_method",
            orientation="h", color="return_rate",
            color_continuous_scale=["#1D9E75","#EF9F27","#D85A30"],
            labels={"return_rate":"Return Rate %","payment_method":""},
            text=pay_ret["return_rate"].apply(lambda v: f"{v:.1f}%"),
        )
        fig2.update_layout(**LAYOUT_DEFAULTS, height=280, coloraxis_showscale=False, showlegend=False)
        fig2.update_traces(textposition="outside")
        st.plotly_chart(fig2, use_container_width=True)

    with c2:
        st.markdown('<p class="section-header">Return Rate by Category</p>', unsafe_allow_html=True)
        items_r = tables["items_rich"].copy()
        cat_ret = items_r.groupby("category").apply(
            lambda df: pd.Series({
                "total":    df["order_id"].nunique(),
                "returned": df[df["order_status"]=="returned"]["order_id"].nunique()
            })
        ).reset_index()
        cat_ret["return_rate"] = (cat_ret["returned"] / cat_ret["total"] * 100).round(1)
        cat_ret = cat_ret.sort_values("return_rate", ascending=True)
        fig3 = px.bar(
            cat_ret, x="return_rate", y="category",
            orientation="h",
            color="category", color_discrete_map=CATEGORY_COLORS,
            labels={"return_rate":"Return Rate %","category":""},
            text=cat_ret["return_rate"].apply(lambda v: f"{v:.1f}%"),
        )
        fig3.update_layout(**LAYOUT_DEFAULTS, height=280, showlegend=False)
        fig3.update_traces(textposition="outside")
        st.plotly_chart(fig3, use_container_width=True)

    # YoY monthly comparison
    st.markdown('<p class="section-header">Year-over-Year Monthly Revenue Comparison</p>', unsafe_allow_html=True)
    orders["year"]  = orders["order_date"].dt.year
    orders["month_n"] = orders["order_date"].dt.month
    yoy = orders[orders["order_status"]=="delivered"].groupby(["year","month_n"])["total_amount"].sum().reset_index()
    yoy["month_name"] = pd.to_datetime(yoy["month_n"].astype(str), format="%m").dt.strftime("%b")
    fig4 = px.line(
        yoy, x="month_name", y="total_amount", color="year",
        color_discrete_map={2024: CLR["teal"], 2025: CLR["blue"]},
        markers=True, labels={"total_amount":"Revenue (PKR)","month_name":"Month","year":"Year"},
    )
    fig4.update_layout(**LAYOUT_DEFAULTS, height=300,
                       yaxis=dict(title="Revenue (PKR)", gridcolor="#eeeeee",
                                  tickformat=".2s"))
    st.plotly_chart(fig4, use_container_width=True)

    st.markdown(
        '<div class="insight-box">💡 <strong>Key Insight:</strong> November is consistently the strongest month '
        'across both years (11.11 + Black Friday effect), while January is the weakest. '
        'April spikes are driven by Eid-ul-Fitr shopping. Consider pre-stocking inventory by mid-March and mid-October.</div>',
        unsafe_allow_html=True
    )


# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 3: PRODUCT ANALYTICS
# ═══════════════════════════════════════════════════════════════════════════════

def page_products(filtered: dict, tables: dict):
    items_r  = tables["items_rich"].copy()
    del_items = items_r[items_r["order_status"] == "delivered"]

    # Top products
    st.markdown('<p class="section-header">Top 10 Products by Revenue</p>', unsafe_allow_html=True)
    prod_agg = del_items.groupby(["product_name","category","brand"]).agg(
        revenue=("line_revenue","sum"),
        units=("quantity","sum"),
        profit=("line_profit","sum"),
    ).reset_index()
    prod_agg["margin"] = (prod_agg["profit"] / prod_agg["revenue"] * 100).round(1)
    top10 = prod_agg.nlargest(10, "revenue").sort_values("revenue")
    top10["revenue_m"] = top10["revenue"] / 1e6

    fig = px.bar(
        top10, x="revenue_m", y="product_name",
        orientation="h", color="margin",
        color_continuous_scale=["#D85A30","#EF9F27","#1D9E75"],
        range_color=[10, 30],
        labels={"revenue_m":"Revenue (M PKR)","product_name":"","margin":"Margin %"},
        text=top10["revenue_m"].apply(lambda v: f"{v:.1f}M"),
        hover_data={"units":True,"margin":True},
    )
    fig.update_layout(**LAYOUT_DEFAULTS, height=360, coloraxis_colorbar=dict(title="Margin %"))
    fig.update_traces(textposition="outside")
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)

    with c1:
        st.markdown('<p class="section-header">Brand Revenue Comparison</p>', unsafe_allow_html=True)
        brand_agg = del_items.groupby("brand").agg(
            revenue=("line_revenue","sum"),
            profit=("line_profit","sum"),
        ).reset_index()
        brand_agg["margin"] = (brand_agg["profit"] / brand_agg["revenue"] * 100).round(1)
        brand_agg = brand_agg.sort_values("revenue", ascending=False).head(10)

        fig2 = px.bar(
            brand_agg, x="brand", y="revenue",
            color="margin", color_continuous_scale=["#D85A30","#EF9F27","#1D9E75"],
            range_color=[10, 30],
            labels={"revenue":"Revenue (PKR)","brand":"","margin":"Margin %"},
            text=brand_agg["revenue"].apply(lambda v: f"{v/1e6:.1f}M"),
        )
        fig2.update_layout(**LAYOUT_DEFAULTS, height=300, coloraxis_showscale=False)
        fig2.update_traces(textposition="outside")
        st.plotly_chart(fig2, use_container_width=True)

    with c2:
        st.markdown('<p class="section-header">Category Profitability Matrix</p>', unsafe_allow_html=True)
        cat_agg = del_items.groupby("category").agg(
            revenue=("line_revenue","sum"),
            profit=("line_profit","sum"),
            units=("quantity","sum"),
        ).reset_index()
        cat_agg["margin"] = (cat_agg["profit"] / cat_agg["revenue"] * 100).round(1)

        fig3 = px.scatter(
            cat_agg, x="revenue", y="margin", size="units",
            color="category", color_discrete_map=CATEGORY_COLORS,
            labels={"revenue":"Revenue (PKR)","margin":"Profit Margin %","units":"Units Sold"},
            text="category",
            size_max=60,
        )
        fig3.add_hline(y=cat_agg["margin"].median(), line_dash="dash",
                       line_color=CLR["gray"], annotation_text="Median margin")
        fig3.add_vline(x=cat_agg["revenue"].median(), line_dash="dash",
                       line_color=CLR["gray"], annotation_text="Median revenue")
        fig3.update_layout(**LAYOUT_DEFAULTS, height=300, showlegend=False,
                           xaxis=dict(tickformat=".2s"))
        fig3.update_traces(textposition="top center")
        st.plotly_chart(fig3, use_container_width=True)

    # Discount impact
    st.markdown('<p class="section-header">Discount Impact on Profit Margin</p>', unsafe_allow_html=True)
    items_copy = del_items.copy()
    items_copy["disc_pct"] = items_copy["discount"] / items_copy["unit_price"].replace(0, np.nan)
    items_copy["disc_band"] = pd.cut(
        items_copy["disc_pct"].fillna(0),
        bins=[-0.001, 0.001, 0.05, 0.15, 1.0],
        labels=["No Discount","< 5%","5–15%","> 15%"]
    )
    disc_agg = items_copy.groupby("disc_band", observed=True).agg(
        revenue=("line_revenue","sum"),
        profit=("line_profit","sum"),
        items=("order_item_id","count"),
    ).reset_index()
    disc_agg["margin"] = (disc_agg["profit"] / disc_agg["revenue"] * 100).round(1)

    fig4 = make_subplots(specs=[[{"secondary_y": True}]])
    fig4.add_trace(go.Bar(
        x=disc_agg["disc_band"].astype(str), y=disc_agg["revenue"]/1e6,
        name="Revenue (M PKR)", marker_color=CLR["teal"],
    ), secondary_y=False)
    fig4.add_trace(go.Scatter(
        x=disc_agg["disc_band"].astype(str), y=disc_agg["margin"],
        name="Profit Margin %", line=dict(color=CLR["coral"], width=2.5),
        mode="lines+markers", marker=dict(size=8),
    ), secondary_y=True)
    fig4.update_layout(
        **LAYOUT_DEFAULTS, height=280,
        yaxis=dict(title="Revenue (M PKR)", gridcolor="#eeeeee"),
        yaxis2=dict(title="Margin %"),
    )
    st.plotly_chart(fig4, use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 4: CUSTOMER ANALYTICS
# ═══════════════════════════════════════════════════════════════════════════════

def page_customers(filtered: dict, tables: dict):
    orders    = tables["orders"].copy()
    customers = tables["customers"].copy()

    delivered = orders[orders["order_status"] == "delivered"]
    clv = delivered.groupby("customer_id").agg(
        lifetime_revenue=("total_amount","sum"),
        lifetime_profit=("profit","sum"),
        n_orders=("order_id","count"),
        last_order=("order_date","max"),
    ).reset_index()
    clv = clv.merge(customers[["customer_id","full_name","city","region","country"]], on="customer_id", how="left")
    clv["days_since"] = (pd.Timestamp.today() - clv["last_order"]).dt.days
    clv["segment"] = clv.apply(lambda r:
        "Champion" if r.lifetime_revenue >= 500000 and r.n_orders >= 5 else
        "Loyal"    if r.lifetime_revenue >= 200000 and r.days_since <= 90  else
        "Recent"   if r.days_since <= 60 else
        "At Risk"  if r.n_orders == 1 and r.days_since > 180 else
        "Standard", axis=1
    )
    clv["avg_order"] = (clv["lifetime_revenue"] / clv["n_orders"]).round(0)

    seg_colors = {"Champion":CLR["amber"],"Loyal":CLR["teal"],"Recent":CLR["blue"],"Standard":CLR["gray"],"At Risk":CLR["coral"]}

    # KPIs
    repeat_n    = (clv["n_orders"] > 1).sum()
    repeat_rate = repeat_n / max(len(clv), 1) * 100
    champion_n  = (clv["segment"] == "Champion").sum()

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Buying Customers", f"{len(clv):,}")
    k2.metric("Repeat Purchase Rate",   f"{repeat_rate:.1f}%")
    k3.metric("Champion Customers",     f"{champion_n}")
    k4.metric("Avg CLV (Delivered)",    fmt_pkr(clv["lifetime_revenue"].mean()))

    # Top 20 CLV bar
    st.markdown('<p class="section-header">Top 20 Customers by Lifetime Value</p>', unsafe_allow_html=True)
    top20 = clv.nlargest(20, "lifetime_revenue").sort_values("lifetime_revenue")
    fig = px.bar(
        top20, x="lifetime_revenue", y="full_name",
        orientation="h", color="segment", color_discrete_map=seg_colors,
        labels={"lifetime_revenue":"Lifetime Revenue (PKR)","full_name":""},
        text=top20["lifetime_revenue"].apply(lambda v: fmt_pkr(v)),
        hover_data={"n_orders":True,"city":True,"segment":True},
    )
    fig.update_layout(**LAYOUT_DEFAULTS, height=420,
                      xaxis=dict(tickformat=".2s", gridcolor="#eeeeee"))
    fig.update_traces(textposition="outside")
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)

    with c1:
        st.markdown('<p class="section-header">Customer Segment Distribution</p>', unsafe_allow_html=True)
        seg_agg = clv.groupby("segment").agg(
            customers=("customer_id","count"),
            revenue=("lifetime_revenue","sum"),
        ).reset_index()
        fig2 = px.pie(seg_agg, values="revenue", names="segment",
                      color="segment", color_discrete_map=seg_colors, hole=0.45)
        fig2.update_layout(**LAYOUT_DEFAULTS, height=280)
        fig2.update_traces(textinfo="label+percent", textposition="outside")
        st.plotly_chart(fig2, use_container_width=True)

    with c2:
        st.markdown('<p class="section-header">Pareto: Customers vs Revenue Share</p>', unsafe_allow_html=True)
        clv_sorted = clv.sort_values("lifetime_revenue", ascending=False).reset_index(drop=True)
        clv_sorted["cum_rev"] = clv_sorted["lifetime_revenue"].cumsum()
        clv_sorted["cum_rev_pct"] = clv_sorted["cum_rev"] / clv_sorted["lifetime_revenue"].sum() * 100
        clv_sorted["cust_pct"] = (clv_sorted.index + 1) / len(clv_sorted) * 100

        fig3 = go.Figure()
        fig3.add_trace(go.Scatter(
            x=clv_sorted["cust_pct"], y=clv_sorted["cum_rev_pct"],
            fill="tozeroy", line=dict(color=CLR["teal"], width=2),
            name="Cumulative Revenue %",
        ))
        fig3.add_shape(type="line", x0=20, x1=20, y0=0, y1=100,
                       line=dict(dash="dash", color=CLR["coral"]))
        fig3.add_annotation(x=20, y=60, text="Top 20% → ~60%",
                            showarrow=True, arrowhead=2, arrowcolor=CLR["coral"])
        fig3.update_layout(
            **LAYOUT_DEFAULTS, height=280,
            xaxis=dict(title="Customers % (ranked by CLV)", gridcolor="#eeeeee"),
            yaxis=dict(title="Cumulative Revenue %", gridcolor="#eeeeee"),
        )
        st.plotly_chart(fig3, use_container_width=True)

    # Regional CLV
    st.markdown('<p class="section-header">CLV by Region</p>', unsafe_allow_html=True)
    reg_clv = clv.groupby("region").agg(
        total_revenue=("lifetime_revenue","sum"),
        avg_clv=("lifetime_revenue","mean"),
        customers=("customer_id","count"),
    ).reset_index().sort_values("total_revenue", ascending=False)

    fig4 = px.bar(
        reg_clv, x="region", y="total_revenue",
        color="region",
        color_discrete_map={"Sindh":CLR["teal"],"Punjab":CLR["blue"],"Diaspora":CLR["amber"],"KPK":CLR["coral"],"Balochistan":CLR["gray"]},
        text=reg_clv["total_revenue"].apply(lambda v: fmt_pkr(v)),
        labels={"total_revenue":"Total Revenue (PKR)","region":"Region"},
        hover_data={"avg_clv":True,"customers":True},
    )
    fig4.update_layout(**LAYOUT_DEFAULTS, height=280, showlegend=False,
                       yaxis=dict(tickformat=".2s", gridcolor="#eeeeee"))
    fig4.update_traces(textposition="outside")
    st.plotly_chart(fig4, use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE 5: RAW DATA EXPLORER
# ═══════════════════════════════════════════════════════════════════════════════

def page_data(filtered: dict, tables: dict):
    st.markdown('<p class="section-header">Interactive Data Explorer</p>', unsafe_allow_html=True)
    tab_names = ["Orders", "Order Items", "Customers", "Products", "Fact Sales"]
    tabs = st.tabs(tab_names)

    datasets = [
        filtered["orders_f"],
        filtered["items_f"],
        tables["customers"],
        tables["products"],
        tables["fact_sales"],
    ]

    for tab, (name, df) in zip(tabs, zip(tab_names, datasets)):
        with tab:
            st.caption(f"{len(df):,} rows · {len(df.columns)} columns")
            col_filter = st.text_input(f"Filter columns ({name})", key=f"col_{name}")
            if col_filter:
                matched = [c for c in df.columns if col_filter.lower() in c.lower()]
                display_df = df[matched] if matched else df
            else:
                display_df = df
            st.dataframe(display_df.head(500), use_container_width=True, height=350)
            csv = display_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                f"⬇ Download {name} CSV",
                csv, f"{name.lower().replace(' ','_')}.csv", "text/csv",
                key=f"dl_{name}"
            )


# ═══════════════════════════════════════════════════════════════════════════════
#  MAIN APP
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    # Load
    tables  = load_all_data()
    tables  = enrich(tables)

    # Sidebar filters
    filters = render_sidebar(tables)

    # Apply filters
    filtered = apply_filters(tables, filters)

    # Page navigation
    st.title("🇵🇰 Pakistan E-Commerce — Business Intelligence Dashboard")
    st.caption("Jan 2024 – Dec 2025 · Seed 42 · PKR (primary currency)")

    page = st.radio(
        "Navigate to",
        ["Executive Overview", "Sales Performance", "Product Analytics", "Customer Analytics", "Data Explorer"],
        horizontal=True,
        label_visibility="collapsed",
    )
    st.divider()

    if page == "Executive Overview":
        page_executive(filtered, tables)
    elif page == "Sales Performance":
        page_sales(filtered, tables)
    elif page == "Product Analytics":
        page_products(filtered, tables)
    elif page == "Customer Analytics":
        page_customers(filtered, tables)
    elif page == "Data Explorer":
        page_data(filtered, tables)


if __name__ == "__main__":
    main()
