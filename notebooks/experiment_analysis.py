import json
import pandas as pd
import numpy as np
from scipy import stats

# 1. Data load karo
orders = pd.read_csv("data/cleaned/orders_cleaned.csv", parse_dates=["created_at_ist"])
customers = pd.read_csv("data/raw/customers.csv")
exp = pd.read_csv("data/raw/experiment_assignment.csv")
rider_cost = pd.read_csv("data/raw/cost_rider_by_hour.csv")
with open("data/raw/cost_sheet.json") as f:
    cost_sheet = json.load(f)

# Margin calculate karo
orders = orders.merge(rider_cost, left_on="order_hour_ist", right_on="hour", how="left")
orders["net_revenue"] = cost_sheet["gross_margin_on_goods"] * (orders["gmv"] - orders["discount"]) + orders["delivery_fee"]
orders["cm_before_store"] = orders["net_revenue"] - orders["rider_cost_per_order"] - cost_sheet["packaging_cost_per_order"]

# --- PART 1: RANDOMIZATION CHECK ---
print("=== 1. RANDOMIZATION & BALANCE CHECKS ===")
counts = exp["experiment_group"].value_counts()
_, srm_p = stats.chisquare([counts["free_delivery"], counts["control"]])
print(f"SRM Check: free_delivery={counts['free_delivery']:,}, control={counts['control']:,} | p-value = {srm_p:.4f}")

exp_cust = exp.merge(customers, on="customer_id", how="left")
_, p_city, _, _ = stats.chi2_contingency(pd.crosstab(exp_cust["experiment_group"], exp_cust["city"]))
print(f"City Balance Chi-Square p-value = {p_city:.4f}")

pre_orders = orders[~orders["since_launch"]].groupby("customer_id").size()
exp_cust["pre_orders"] = exp_cust["customer_id"].map(pre_orders).fillna(0)
_, p_pre = stats.ttest_ind(
    exp_cust.loc[exp_cust["experiment_group"] == "free_delivery", "pre_orders"],
    exp_cust.loc[exp_cust["experiment_group"] == "control", "pre_orders"],
    equal_var=False
)
print(f"Pre-launch Orders Balance p-value = {p_pre:.4f}")

# --- PART 2: EXPERIMENT METRICS (SINCE LAUNCH, NIGHT ORDERS) ---
night_sl = orders[orders["since_launch"] & orders["is_night"]].copy()
user_night = night_sl.groupby("customer_id").agg(
    night_orders=("order_id", "count"),
    night_gmv=("gmv", "sum"),
    night_cm=("cm_before_store", "sum")
).reset_index()

u = exp.merge(user_night, on="customer_id", how="left").fillna({"night_orders": 0, "night_gmv": 0, "night_cm": 0})
u["converted"] = (u["night_orders"] > 0).astype(int)

def summarize_test(s_t, s_c, metric_name):
    m_t, m_c = s_t.mean(), s_c.mean()
    diff = m_t - m_c
    lift = (diff / m_c) * 100 if m_c != 0 else np.nan
    se = np.sqrt(s_t.var(ddof=1) / len(s_t) + s_c.var(ddof=1) / len(s_c))
    ci_l, ci_h = diff - 1.96 * se, diff + 1.96 * se
    _, p = stats.ttest_ind(s_t, s_c, equal_var=False)
    sig = "YES" if p < 0.05 else "NO"
    print(f"{metric_name:<35} | FD: {m_t:>7.4f} | Ctrl: {m_c:>7.4f} | Lift: {lift:>+6.2f}% | 95% CI: [{ci_l:>+7.4f}, {ci_h:>+7.4f}] | p={p:.2e} | Sig: {sig}")

print("\n=== 2. TREATMENT EFFECT (FREE DELIVERY vs CONTROL) ===")
fd_u = u[u["experiment_group"] == "free_delivery"]
ct_u = u[u["experiment_group"] == "control"]
summarize_test(fd_u["converted"], ct_u["converted"], "Night Conversion Rate")
summarize_test(fd_u["night_orders"], ct_u["night_orders"], "Night Orders / Assigned User")
summarize_test(fd_u["night_cm"], ct_u["night_cm"], "Night CM (before store) / User")

night_exp = night_sl.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")
fd_o = night_exp[night_exp["experiment_group"] == "free_delivery"]
ct_o = night_exp[night_exp["experiment_group"] == "control"]
summarize_test(fd_o["gmv"], ct_o["gmv"], "Night AOV (GMV)")
summarize_test(fd_o["cm_before_store"], ct_o["cm_before_store"], "Night CM (before store) / Order")

# --- PART 3: NOVELTY EFFECT (WEEK-BY-WEEK) ---
print("\n=== 3. NOVELTY EFFECT (WEEK-BY-WEEK SINCE LAUNCH) ===")
night_exp["launch_week"] = ((night_exp["created_at_ist"] - pd.Timestamp("2026-09-28")).dt.days // 7) + 1
wk = night_exp.groupby(["launch_week", "experiment_group"]).size().unstack(fill_value=0)
wk["fd_per_user"] = wk["free_delivery"] / counts["free_delivery"]
wk["ctrl_per_user"] = wk["control"] / counts["control"]
wk["lift_pct"] = (wk["fd_per_user"] - wk["ctrl_per_user"]) / wk["ctrl_per_user"] * 100
print(wk[["free_delivery", "control", "fd_per_user", "ctrl_per_user", "lift_pct"]].round(4).to_string())

# Save weekly novelty table for Dashboard
wk.reset_index().to_csv("data/cleaned/experiment_weekly_novelty.csv", index=False)
print("\nSaved weekly novelty data to data/cleaned/experiment_weekly_novelty.csv")