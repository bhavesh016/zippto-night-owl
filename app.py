import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

st.set_page_config(page_title="Zippto Night Owl — Executive Dashboard", layout="wide")

@st.cache_data
def load_data():
    df = pd.read_csv("data/cleaned/dashboard_data.csv.gz")
    novelty = pd.read_csv("data/cleaned/experiment_weekly_novelty.csv")
    return df, novelty

df, novelty = load_data()

st.title("🦉 Zippto Night Owl: Profitability & Experiment Dashboard")
st.caption("India AI Open Round 2 | Cleaned Delivered Orders Since Launch (28 Sep – 22 Nov 2026, 8 Weeks)")

# --- SIDEBAR FILTERS (M5) ---
st.sidebar.header("Filters")
cities = st.sidebar.multiselect("City", sorted(df["city"].unique()), default=sorted(df["city"].unique()))
hour_bands = st.sidebar.multiselect("Hour Band", sorted(df["hour_band"].unique()), default=sorted(df["hour_band"].unique()))
weeks = st.sidebar.multiselect("Launch Week (1–8)", sorted(df["launch_week"].unique()), default=sorted(df["launch_week"].unique()))
exp_groups = st.sidebar.multiselect("Experiment Group", sorted(df["experiment_group"].dropna().unique()), default=sorted(df["experiment_group"].dropna().unique()))

f = df[
    (df["city"].isin(cities)) &
    (df["hour_band"].isin(hour_bands)) &
    (df["launch_week"].isin(weeks)) &
    (df["experiment_group"].isin(exp_groups))
].copy()

if f.empty:
    st.warning("No data matches the selected filters. Please select at least one option in each filter.")
    st.stop()

# --- FIXED NIGHT STORE COST CALCULATION ---
# 4 night-enabled stores per city, 7 nights per week, ₹2,300 per store-night
night_selected = "00-04 (Night)" in hour_bands
num_cities = len(cities)
num_weeks = len(weeks)
# Scale store cost proportionally if only one experiment group is selected (~50% traffic)
exp_scale = len(exp_groups) / 2.0
total_night_store_cost = (num_cities * 4) * (num_weeks * 7) * 2300.0 * exp_scale if night_selected else 0.0

# --- KPI ROW (M5) ---
total_orders = len(f)
total_gmv = f["gmv"].sum()
aov = f["gmv"].mean()
on_time_pct = f["on_time"].mean() * 100
cust_counts = f.groupby("customer_id").size()
repeat_rate = (cust_counts >= 2).mean() * 100
cm_per_order = (f["cm_before_store"].sum() - total_night_store_cost) / total_orders

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Delivered Orders", f"{total_orders:,}")
k2.metric("Gross GMV", f"₹{total_gmv/1e7:.2f} Cr")
k3.metric("AOV", f"₹{aov:.2f}")
k4.metric("Margin / Order", f"₹{cm_per_order:.2f}")
k5.metric("Repeat Rate", f"{repeat_rate:.1f}%")
k6.metric("On-Time %", f"{on_time_pct:.1f}%")

st.divider()

# --- TABS ---
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Unit Economics & Drill-Down",
    "🧪 A/B Experiment & Novelty",
    "🔮 Bonus: Halo Effect & Forecast",
    "💬 Bonus: Ask the Data",
    "🎛️ CFO What-If Simulator"
])

with tab1:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Night Contribution Margin by City")
        nf = f[f["is_night"]]
        if not nf.empty:
            city_rows = []
            for c, grp in nf.groupby("city"):
                c_cost = 4 * (num_weeks * 7) * 2300.0 * exp_scale
                cm = (grp["cm_before_store"].sum() - c_cost) / len(grp)
                city_rows.append({"City": c, "Night Orders": len(grp), "CM / Order (₹)": round(cm, 2)})
            cdf = pd.DataFrame(city_rows).sort_values("CM / Order (₹)")
            fig = px.bar(cdf, x="City", y="CM / Order (₹)", color="CM / Order (₹)",
                         color_continuous_scale="RdYlGn", text="CM / Order (₹)")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Select '00-04 (Night)' in Hour Band to view Night City Margin.")

    with c2:
        st.subheader("Orders & Margin (Before Store Cost) by Hour Band")
        hb = f.groupby("hour_band").agg(
            Orders=("order_id", "count"),
            AOV=("gmv", "mean"),
            CM_Before_Store=("cm_before_store", "mean")
        ).reset_index().round(2)
        fig2 = px.bar(hb, x="hour_band", y="CM_Before_Store", text="CM_Before_Store",
                      labels={"hour_band": "Hour Band", "CM_Before_Store": "Avg CM Before Store (₹)"})
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("City × Week Drill-Down")
    drill = f.groupby(["city", "launch_week"]).agg(
        Orders=("order_id", "count"),
        GMV=("gmv", "sum"),
        AOV=("gmv", "mean"),
        On_Time_Pct=("on_time", lambda x: x.mean() * 100),
        CM_Before_Store=("cm_before_store", "mean")
    ).reset_index().round(2)
    st.dataframe(drill, use_container_width=True, hide_index=True)

with tab2:
    st.subheader("Free Delivery vs Control: Week-by-Week Novelty Decay")
    fig3 = px.line(novelty, x="launch_week", y="lift_pct", markers=True,
                   labels={"launch_week": "Week Since Launch", "lift_pct": "Lift vs Control (%)"},
                   title="Free Delivery Lift Decays from +36.6% (Week 1) to -0.03% (Week 8)")
    fig3.add_hline(y=0, line_dash="dash", line_color="red")
    st.plotly_chart(fig3, use_container_width=True)
    st.dataframe(novelty.round(4), use_container_width=True, hide_index=True)

with tab3:
    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Bonus 1: Do Night Users Order More During the Day?")
        night_users = set(df[df["is_night"]]["customer_id"].unique())
        day_df = df[~df["is_night"]].copy()
        day_df["user_type"] = day_df["customer_id"].isin(night_users).map({True: "Night + Day Users", False: "Day-Only Users"})
        halo = day_df.groupby(["user_type", "customer_id"]).size().reset_index(name="day_orders")
        halo_summary = halo.groupby("user_type")["day_orders"].agg(["count", "mean"]).reset_index()
        halo_summary.columns = ["User Segment", "Active Customers", "Avg Day Orders / Customer"]
        st.dataframe(halo_summary.round(2), use_container_width=True, hide_index=True)
        st.caption("Insight: Night users show higher daytime order frequency, indicating high-intent power users rather than purely incremental habit creation.")

    with col_b:
        st.subheader("Bonus 2: 4-Week Night Demand Forecast (Weeks 9–12)")
        wk_night = df[df["is_night"]].groupby("launch_week").size().reset_index(name="night_orders")
        coef = np.polyfit(wk_night["launch_week"], wk_night["night_orders"], 1)
        future_weeks = pd.DataFrame({"launch_week": [9, 10, 11, 12]})
        future_weeks["night_orders"] = np.round(np.polyval(coef, future_weeks["launch_week"])).astype(int)
        wk_night["Type"] = "Actual"
        future_weeks["Type"] = "Forecast"
        fc = pd.concat([wk_night, future_weeks], ignore_index=True)
        fig4 = px.line(fc, x="launch_week", y="night_orders", color="Type", markers=True,
                       labels={"launch_week": "Launch Week", "night_orders": "Weekly Night Orders"})
        st.plotly_chart(fig4, use_container_width=True)

with tab4:
    st.subheader("Bonus 3: Ask the Data (Interactive Q&A)")
    q = st.text_input("Ask a question about Zippto Night Owl (e.g., 'worst city', 'margin', 'lift', 'novelty', 'on-time', 'repeat rate'):")
    if q:
        ql = q.lower()
        if "worst" in ql or "city" in ql:
            st.success("**Hyderabad** has the worst night contribution margin at **₹-52.14/order**, followed by **Gurugram (₹-50.65/order)**. **Bengaluru (₹-1.77/order)** is closest to break-even.")
        elif "margin" in ql or "profit" in ql or "money" in ql:
            st.success("Night orders are **loss-making at ₹-21.52/order** (vs **+₹97.17/order** for Day). Variable margin is +₹48.71/order, but fixed night store cost (₹70.23/order) pushes it negative.")
        elif "lift" in ql or "experiment" in ql or "novelty" in ql or "free" in ql:
            st.success("Free delivery showed a **+14.85% overall lift** in night orders/user, but it was driven by a **novelty effect** — decaying from **+36.6% in Week 1 to -0.03% in Week 8** while burning **₹24.73/order** in margin.")
        elif "on-time" in ql or "time" in ql:
            st.success("Night orders have a higher On-Time % (**80.31%**) compared to Day orders (**66.58%**), likely due to lower traffic.")
        elif "repeat" in ql:
            st.success("Night repeat rate is **85.72%** (7,687 out of 8,968 night customers placed 2 or more night orders since launch).")
        else:
            st.info("Try asking about: **worst city**, **margin / profit**, **experiment lift / novelty**, **on-time %**, or **repeat rate**.")





with tab5:
    st.subheader("🎛️ CFO What-If Simulator: Path to Night Break-Even")
    st.caption("Adjust night delivery fee and active night stores per city to simulate new contribution margins (based on 8-week night volume).")

    s1, s2 = st.columns(2)
    sim_fee = s1.slider("Proposed Night Delivery Fee (₹)", min_value=0, max_value=40, value=25, step=5)
    sim_stores = s2.slider("Night-Enabled Stores per City", min_value=1, max_value=4, value=2, step=1)

    night_all = df[df["is_night"]].copy()
    # Replace actual delivery fee with simulated fee
    sim_net_rev = 0.22 * (night_all["gmv"] - night_all["discount"]) + sim_fee
    night_all["sim_cm_before_store"] = sim_net_rev - night_all["rider_cost_per_order"] - night_all["packaging_cost"]

    sim_rows = []
    for city, grp in night_all.groupby("city"):
        actual_store_cost = 4 * 56 * 2300.0
        actual_cm = (grp["cm_before_store"].sum() - actual_store_cost) / len(grp)

        new_store_cost = sim_stores * 56 * 2300.0
        new_cm = (grp["sim_cm_before_store"].sum() - new_store_cost) / len(grp)

        sim_rows.append({
            "City": city,
            "Night Orders": len(grp),
            "Actual CM / Order (₹)": round(actual_cm, 2),
            "Simulated CM / Order (₹)": round(new_cm, 2),
            "Change (₹)": round(new_cm - actual_cm, 2),
            "Status": "✅ Profitable" if new_cm > 0 else "❌ Loss-Making"
        })

    sim_df = pd.DataFrame(sim_rows).sort_values("Simulated CM / Order (₹)", ascending=False)
    st.dataframe(sim_df, use_container_width=True, hide_index=True)

    fig_sim = px.bar(
        sim_df, x="City", y=["Actual CM / Order (₹)", "Simulated CM / Order (₹)"],
        barmode="group", title="Actual vs Simulated Night Contribution Margin per Order"
    )
    fig_sim.add_hline(y=0, line_dash="dash", line_color="red")
    st.plotly_chart(fig_sim, use_container_width=True)