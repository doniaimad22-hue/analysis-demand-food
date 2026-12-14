"""Food Demand Analysis: Streamlit dashboard for the meal-delivery project.

Run from the project root:  streamlit run app.py
Reads the raw CSV files from data/raw/ (never modified) and, if present,
the forecast from reports/forecast_test.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy import stats

ROOT = Path(__file__).parent
RAW = ROOT / "data" / "raw"
FORECAST = ROOT / "reports" / "forecast_test.csv"
INK, TEAL, AMBER, SLATE = "#14213D", "#1F7A8C", "#F2A541", "#8D99AE"
PALETTE = [TEAL, AMBER, INK, SLATE, "#C1666B", "#6A994E"]

st.set_page_config(page_title="Food Demand Analysis", page_icon="🍽️", layout="wide")
st.markdown(
    """<style>
.block-container{padding-top:2rem;max-width:1400px}
[data-testid="stMetric"]{background:#F5F7FA;border:1px solid #E1E6EE;border-radius:10px;padding:14px 18px}
h1,h2,h3{color:#14213D}
</style>""",
    unsafe_allow_html=True,
)


def style(fig, title, height=380):
    fig.update_layout(
        title=dict(text=title, font=dict(size=17, color=INK)),
        template="plotly_white", height=height, colorway=PALETTE,
        margin=dict(l=10, r=10, t=60, b=10), legend=dict(orientation="h", y=-0.2),
    )
    return fig


@st.cache_data(show_spinner="Loading data...")
def load() -> pd.DataFrame:
    tr = pd.read_csv(RAW / "train.csv")
    me = pd.read_csv(RAW / "meal_info.csv")
    ce = pd.read_csv(RAW / "fulfilment_center_info.csv")
    df = tr.merge(me, on="meal_id", how="left", validate="m:1").merge(
        ce, on="center_id", how="left", validate="m:1")
    assert len(df) == len(tr) and df.num_orders.sum() == tr.num_orders.sum()
    df["promo"] = ((df.emailer_for_promotion == 1) | (df.homepage_featured == 1)).astype(int)
    df["disc"] = (df.base_price - df.checkout_price) / df.base_price
    df["rev"] = df.checkout_price * df.num_orders
    df["key"] = df.center_id * 10_000 + df.meal_id
    return df


@st.cache_data(show_spinner=False)
def pair_table(_d, flag, sig):
    """Mean orders per meal-center with the flag off and on (same meal, same center)."""
    g = _d.groupby(["key", flag]).num_orders.mean().unstack()
    if g.shape[1] < 2:
        return pd.DataFrame(columns=["off", "on"])
    g = g.dropna()
    g.columns = ["off", "on"]
    return g


@st.cache_data(show_spinner=False)
def category_lift(_d, sig):
    g = _d.groupby(["key", "category", "promo"]).num_orders.mean().unstack()
    if g.shape[1] < 2:
        return pd.Series(dtype=float)
    g = g.dropna()
    on, off = g[1].groupby(level="category").sum(), g[0].groupby(level="category").sum()
    return (on / off - 1).sort_values()


missing = [n for n in ("train.csv", "meal_info.csv", "fulfilment_center_info.csv") if not (RAW / n).exists()]
if missing:
    st.error(f"Missing {', '.join(missing)} in data/raw/. Copy the CSV files there and reload.")
    st.stop()

df = load()

with st.sidebar:
    st.header("Filters")
    w0, w1 = int(df.week.min()), int(df.week.max())
    weeks = st.slider("Weeks", w0, w1, (w0, w1))
    all_types, all_cats = sorted(df.center_type.unique()), sorted(df.category.unique())
    types = st.multiselect("Center type", all_types, default=all_types)
    cats = st.multiselect("Category", all_cats, default=all_cats)
    st.caption("KPIs and charts follow these filters. The forecast tab always uses all data.")

f = df[df.week.between(*weeks) & df.center_type.isin(types) & df.category.isin(cats)]
if f.empty:
    st.warning("No rows match these filters. Widen the week range or select more categories.")
    st.stop()
sig = (weeks, tuple(types), tuple(cats))

st.title("Food Demand Analysis")
st.caption(f"Showing {len(f):,} rows from {f.center_id.nunique()} centers, "
           f"{f.meal_id.nunique()} meals and {f.week.nunique()} weeks.")

wk = f.groupby("week").num_orders.sum()
k = st.columns(5)
k[0].metric("Total orders", f"{f.num_orders.sum():,}")
k[1].metric("Average weekly orders", f"{wk.mean():,.0f}")
k[2].metric("Revenue", f"{f.rev.sum() / 1e9:,.2f}B")
k[3].metric("Average discount", f"{f.disc.mean():.1%}")
k[4].metric("Rows with a promotion", f"{f.promo.mean():.1%}")

t_demand, t_centers, t_promo, t_disc, t_vol, t_fc = st.tabs(
    ["Demand", "Centers", "Promotions", "Discounts", "Volatility", "Forecast"])

# ---------------------------------------------------------------- Demand
with t_demand:
    d = wk.rename("orders").reset_index()
    fig = px.line(d, x="week", y="orders", color_discrete_sequence=[SLATE])
    fig.update_traces(name="Weekly orders", showlegend=True)
    if st.toggle("Show 4-week average", value=True):
        fig.add_scatter(x=d.week, y=d.orders.rolling(4, min_periods=1).mean(),
                        name="4-week average", line=dict(color=TEAL, width=3))
    st.plotly_chart(style(fig, f"Weekly orders range from {wk.min():,.0f} to {wk.max():,.0f}"),
                    width="stretch")

    a, b = st.columns(2)
    cat = f.groupby("category").num_orders.sum().sort_values()
    fig = px.bar(x=cat.values / 1e6, y=cat.index, orientation="h", color_discrete_sequence=[TEAL])
    fig.update_layout(xaxis_title="Orders (millions)", yaxis_title=None)
    a.plotly_chart(style(fig, f"{cat.index[-1]} is {cat.iloc[-1] / cat.sum():.0%} of orders", 460),
                   width="stretch")

    ml = f.groupby("meal_id").num_orders.sum().sort_values(ascending=False)
    cs = ml.cumsum() / ml.sum() * 100
    n80 = int((cs < 80).sum() + 1)
    fig = px.line(x=range(1, len(cs) + 1), y=cs.values, color_discrete_sequence=[TEAL])
    fig.add_hline(y=80, line_dash="dash", line_color=SLATE)
    fig.update_layout(xaxis_title="Meals ranked by orders", yaxis_title="Cumulative % of orders")
    b.plotly_chart(style(fig, f"{n80} of {len(ml)} meals make 80% of orders", 460),
                   width="stretch")

# --------------------------------------------------------------- Centers
with t_centers:
    cm = (f.groupby("center_id")
          .agg(orders=("num_orders", "sum"), center_type=("center_type", "first"),
               op_area=("op_area", "first"), city_code=("city_code", "first"))
          .reset_index())
    means = cm.groupby("center_type").orders.mean()
    a, b = st.columns(2)
    fig = px.box(cm, x="center_type", y="orders", color="center_type", points="all",
                 hover_data=["center_id"])
    fig.update_layout(showlegend=False, xaxis_title=None, yaxis_title="Total orders per center")
    a.plotly_chart(style(fig, f"{means.idxmax()} centers average the most orders ({means.max() / 1e6:.1f}M)"),
                   width="stretch")
    fig = px.scatter(cm, x="op_area", y="orders", color="center_type", hover_data=["center_id"])
    fig.update_layout(xaxis_title="Operating area", yaxis_title="Total orders per center")
    r = np.corrcoef(cm.op_area, cm.orders)[0, 1] if len(cm) > 2 else np.nan
    b.plotly_chart(style(fig, f"Larger operating areas go with more orders (r = {r:.2f})"),
                   width="stretch")
    groups = [g.orders.values for _, g in cm.groupby("center_type") if len(g) > 1]
    if len(groups) > 1:
        st.caption(f"Kruskal-Wallis test across center types: p = {stats.kruskal(*groups).pvalue:.2g}")
    st.subheader("Top 10 centers")
    top = cm.sort_values("orders", ascending=False).head(10)
    top["share"] = top.orders / cm.orders.sum()
    st.dataframe(top, hide_index=True, width="stretch", column_config={
        "orders": st.column_config.NumberColumn("Orders", format="%d"),
        "share": st.column_config.NumberColumn("Share of orders", format="percent")})

# ------------------------------------------------------------ Promotions
with t_promo:
    label = st.radio("Promotion type", ["Email promotion", "Homepage feature", "Either"], horizontal=True)
    flag = {"Email promotion": "emailer_for_promotion", "Homepage feature": "homepage_featured",
            "Either": "promo"}[label]
    p = pair_table(f, flag, sig + (flag,))
    if len(p) < 10:
        st.info("Too few meal-center pairs have both promoted and unpromoted weeks under these filters.")
    else:
        lift = p.on.sum() / p.off.sum() - 1
        try:
            pv = stats.wilcoxon(p.on, p.off).pvalue
        except ValueError:
            pv = np.nan
        m = st.columns(4)
        m[0].metric("Pairs compared", f"{len(p):,}")
        m[1].metric("Average orders without", f"{p.off.mean():,.0f}")
        m[2].metric("Average orders with", f"{p.on.mean():,.0f}", f"{lift:+.0%}")
        m[3].metric("Pairs with higher orders", f"{(p.on > p.off).mean():.1%}")
        a, b = st.columns(2)
        long = p.melt(var_name="promotion", value_name="orders")
        long["promotion"] = long.promotion.map({"off": "Without", "on": "With"})
        fig = px.box(long, x="promotion", y="orders", color="promotion", points=False,
                     color_discrete_map={"Without": SLATE, "With": AMBER})
        fig.update_layout(showlegend=False, xaxis_title=None)
        a.plotly_chart(style(fig, f"{label}: orders rise {lift:.0%} for the same meal in the same center"),
                       width="stretch")
        cl = category_lift(f, sig)
        if not cl.empty:
            fig = px.bar(x=cl.values * 100, y=cl.index, orientation="h", color_discrete_sequence=[AMBER])
            fig.update_layout(xaxis_title="Lift in orders, %", yaxis_title=None)
            b.plotly_chart(style(fig, f"Lift is largest in {cl.index[-1]} (any promotion)"),
                           width="stretch")
        st.caption(f"Paired Wilcoxon test: p = {pv:.2g}. This is an association in observed data, "
                   "not proof that the promotion causes the increase.")

# -------------------------------------------------------------- Discounts
with t_disc:
    band = pd.cut(f.disc, [-1, -1e-4, 1e-4, 0.1, 0.2, 1],
                  labels=["Markup", "None", "0-10%", "10-20%", "Over 20%"])
    tmp = f.assign(band=band)
    allr = tmp.groupby("band", observed=True).num_orders.mean().rename("All rows")
    nop = tmp[tmp.promo == 0].groupby("band", observed=True).num_orders.mean().rename("Without promotion")
    comb = pd.concat([allr, nop], axis=1).reset_index().melt(id_vars="band", var_name="rows", value_name="orders")
    a, b = st.columns(2)
    fig = px.bar(comb, x="band", y="orders", color="rows", barmode="group",
                 color_discrete_map={"All rows": SLATE, "Without promotion": TEAL})
    fig.update_layout(xaxis_title="Discount band", yaxis_title="Average orders")
    a.plotly_chart(style(fig, "Average orders by discount band"), width="stretch")
    s = f.sample(min(len(f), 20000), random_state=1).assign(discount_pct=lambda x: x.disc * 100)
    fig = px.scatter(s, x="discount_pct", y="num_orders", opacity=0.25, color_discrete_sequence=[TEAL])
    fig.update_layout(xaxis_title="Discount, %", yaxis_title="Orders", yaxis_range=[0, 1500])
    b.plotly_chart(style(fig, "Discount and orders: a loose relationship"), width="stretch")
    dp = f.groupby("promo").disc.mean()
    n = f[f.promo == 0]
    m = st.columns(3)
    m[0].metric("Correlation, all rows", f"{f.disc.corr(f.num_orders):.2f}")
    m[1].metric("Correlation, no promotion", f"{n.disc.corr(n.num_orders):.2f}" if len(n) > 2 else "n/a")
    m[2].metric("Average discount: promoted vs not",
                f"{dp.get(1, np.nan):.1%} vs {dp.get(0, np.nan):.1%}")
    st.caption("Promotions usually come with deeper discounts, so the overall link mixes two effects. "
               "Compare the bars without promotion to see the discount on its own.")

# ------------------------------------------------------------- Volatility
with t_vol:
    mv = f.groupby("meal_id").num_orders.agg(["mean", "std", "sum"])
    mv["cv"] = mv["std"] / mv["mean"]
    meals = df[["meal_id", "category", "cuisine"]].drop_duplicates("meal_id").set_index("meal_id")
    mv = mv.join(meals).dropna(subset=["cv"]).reset_index()
    mv["priority"] = mv.cv.rank(ascending=False) + mv["sum"].rank(ascending=False)
    hi = mv[(mv.cv > mv.cv.median()) & (mv["sum"] > mv["sum"].median())]
    m = st.columns(3)
    m[0].metric("High-volume, high-volatility meals", f"{len(hi)}")
    m[1].metric("Their share of orders", f"{hi['sum'].sum() / mv['sum'].sum():.0%}")
    m[2].metric("Highest CV", f"{mv.cv.max():.2f}")
    fig = px.scatter(mv, x=mv["sum"] / 1e6, y="cv", color="category", hover_data=["meal_id", "cuisine"])
    fig.update_layout(xaxis_title="Total orders (millions)", yaxis_title="CV (std / mean)")
    st.plotly_chart(style(fig, "Several top-selling meals are also highly volatile", 440),
                    width="stretch")
    st.subheader("Meals that need extra safety stock")
    st.caption("Ranked by volatility and volume together.")
    cols = ["meal_id", "category", "cuisine", "mean", "cv", "sum"]
    st.dataframe(mv.sort_values("priority").head(10)[cols].round(2), hide_index=True,
                 width="stretch")

# --------------------------------------------------------------- Forecast
with t_fc:
    if not FORECAST.exists():
        st.info("Run notebooks/analysis.ipynb to create reports/forecast_test.csv.")
    else:
        fc = pd.read_csv(FORECAST)
        fw = fc.groupby("week").predicted_orders.sum()
        hist = df.groupby("week").num_orders.sum().tail(30)
        fig = go.Figure()
        fig.add_scatter(x=hist.index, y=hist.values, name="Actual", line=dict(color=SLATE, width=2))
        fig.add_scatter(x=fw.index, y=fw.values, name="Forecast", mode="lines+markers",
                        line=dict(color=AMBER, width=3, dash="dash"))
        fig.update_layout(xaxis_title="Week", yaxis_title="Total orders")
        st.plotly_chart(style(fig, f"Forecast for weeks {fw.index.min()} to {fw.index.max()} "
                                   "against the last 30 weeks"), width="stretch")
        st.caption("Forecast values come from reports/forecast_test.csv (Random Forest trained on all weeks).")
        st.subheader("How accurate is it?")
        st.caption("Validation on weeks 136-145 with a model trained on weeks 1-135, "
                   "from notebooks/analysis.ipynb. Error is MAE per meal-center-week; lower is better.")
        m = st.columns(3)
        m[0].metric("Previous-week baseline", "110.3")
        m[1].metric("Linear Regression", "75.6")
        m[2].metric("Random Forest", "71.2", "-35.5% vs baseline", delta_color="inverse")
        st.caption("For weekly company totals the Random Forest and the baseline are similar (about 6% error), "
                   "so the gain is in ordering per center and meal.")
        fm = fc.merge(df[["meal_id", "category"]].drop_duplicates("meal_id"), on="meal_id", how="left")
        by_cat = fm.groupby("category").predicted_orders.sum().sort_values().rename("Forecast orders")
        fig = px.bar(x=by_cat.values / 1e6, y=by_cat.index, orientation="h", color_discrete_sequence=[AMBER])
        fig.update_layout(xaxis_title="Forecast orders (millions)", yaxis_title=None)
        st.plotly_chart(style(fig, "Forecast orders by category", 440), width="stretch")
        st.download_button("Download forecast CSV", fc.to_csv(index=False), "forecast_test.csv", "text/csv")

with st.expander("About this dashboard and its limits"):
    st.markdown(
        "- Data: 77 centers, 51 meals and 145 weeks from `data/raw/` (never modified).\n"
        "- Promotion effects compare the same meal in the same center with and without the promotion.\n"
        "- The data is observational: associations are not proof of cause.\n"
        "- Promotions and discounts overlap, so their separate effects cannot be fully split.\n"
        "- Cities and regions are coded, and there are no costs, so revenue is not profit.\n"
        "- Missing meal-center weeks may mean the meal was not offered, so averages use observed weeks.")
