import pandas as pd

# Enriched since-launch orders load karo
sl = pd.read_csv("data/cleaned/orders_since_launch_enriched.csv", parse_dates=["created_at_ist"])
exp = pd.read_csv("data/raw/experiment_assignment.csv")[["customer_id", "experiment_group"]]

# Experiment group, launch_week, aur on_time add karo
sl = sl.merge(exp, on="customer_id", how="left")
sl["launch_week"] = ((sl["created_at_ist"] - pd.Timestamp("2026-09-28")).dt.days // 7) + 1
sl["on_time"] = sl["delivered_minutes"] <= sl["promised_minutes"]

# Sirf dashboard ke kaam ke columns rakho
cols = [
    "order_id", "customer_id", "city", "hour_band", "is_night", "period",
    "launch_week", "experiment_group", "gmv", "discount", "delivery_fee",
    "net_revenue", "rider_cost_per_order", "packaging_cost", "cm_before_store", "on_time"
]
sl[cols].to_csv("data/cleaned/dashboard_data.csv.gz", index=False, compression="gzip")
print("Saved lightweight file: data/cleaned/dashboard_data.csv.gz")