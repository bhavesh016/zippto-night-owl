import json
import pandas as pd

# 1. Cleaned orders, stores, rider costs aur cost sheet load karo
orders = pd.read_csv("data/cleaned/orders_cleaned.csv", parse_dates=["created_at_ist"])
stores = pd.read_csv("data/raw/stores.csv")
rider_cost = pd.read_csv("data/raw/cost_rider_by_hour.csv")
with open("data/raw/cost_sheet.json") as f:
    cost_sheet = json.load(f)

# Sirf 'since launch' (28 Sep 2026 se) orders lo
sl = orders[orders["since_launch"]].copy()

# Rider cost merge karo hour ke basis par
sl = sl.merge(rider_cost, left_on="order_hour_ist", right_on="hour", how="left")

# Order-level revenue & variable costs
sl["net_revenue"] = cost_sheet["gross_margin_on_goods"] * (sl["gmv"] - sl["discount"]) + sl["delivery_fee"]
sl["packaging_cost"] = cost_sheet["packaging_cost_per_order"]
sl["cm_before_store"] = sl["net_revenue"] - sl["rider_cost_per_order"] - sl["packaging_cost"]

# Total nights since launch (56 nights: 28 Sep to 22 Nov 2026)
num_nights = (sl["created_at_ist"].dt.normalize().max() - pd.Timestamp("2026-09-28")).days + 1
night_stores_total = stores["night_enabled"].sum()
total_night_store_cost = night_stores_total * num_nights * cost_sheet["night_store_cost_per_store_per_night_inr"]

print(f"=== UNIT ECONOMICS SUMMARY (SINCE LAUNCH: {num_nights} NIGHTS) ===")
day_df = sl[~sl["is_night"]]
night_df = sl[sl["is_night"]]

day_cm = day_df["cm_before_store"].mean()
night_store_cost_per_order = total_night_store_cost / len(night_df)
night_cm = (night_df["cm_before_store"].sum() - total_night_store_cost) / len(night_df)

print(f"Day Orders:   {len(day_df):>7,} | CM / Order: ₹{day_cm:>6.2f}")
print(f"Night Orders: {len(night_df):>7,} | CM before Store: ₹{night_df['cm_before_store'].mean():>6.2f} | Store Cost/Ord: ₹{night_store_cost_per_order:>6.2f} | Final CM / Order: ₹{night_cm:>6.2f}")

# City-wise Night Unit Economics
print("\n=== NIGHT CONTRIBUTION MARGIN BY CITY ===")
city_rows = []
for city, grp in night_df.groupby("city"):
    n_stores = stores[(stores["city"] == city) & (stores["night_enabled"])].shape[0]
    c_store_cost = n_stores * num_nights * cost_sheet["night_store_cost_per_store_per_night_inr"]
    cm_before = grp["cm_before_store"].mean()
    store_per_ord = c_store_cost / len(grp)
    final_cm = (grp["cm_before_store"].sum() - c_store_cost) / len(grp)
    city_rows.append({
        "City": city, "Night_Orders": len(grp), "Night_Stores": n_stores,
        "CM_Before_Store": round(cm_before, 2), "Store_Cost_Per_Order": round(store_per_ord, 2),
        "Final_CM_Per_Order": round(final_cm, 2)
    })

city_summary = pd.DataFrame(city_rows).sort_values("Final_CM_Per_Order")
print(city_summary.to_string(index=False))

# Hour-band summary (M2 requirement: by hour band and city)
def get_hour_band(h):
    if 0 <= h <= 3: return "00-04 (Night)"
    elif 4 <= h <= 11: return "04-12 (Morning)"
    elif 12 <= h <= 17: return "12-18 (Afternoon)"
    else: return "18-24 (Evening)"

sl["hour_band"] = sl["order_hour_ist"].apply(get_hour_band)
print("\n=== MARGIN BEFORE STORE COST BY HOUR BAND ===")
hb = sl.groupby("hour_band").agg(
    Orders=("order_id", "count"),
    Avg_GMV=("gmv", "mean"),
    Avg_Net_Rev=("net_revenue", "mean"),
    Avg_Rider=("rider_cost_per_order", "mean"),
    Avg_CM_Before_Store=("cm_before_store", "mean")
).round(2)
print(hb.to_string())

# Save enriched dataset for Dashboard & further analysis
sl.to_csv("data/cleaned/orders_since_launch_enriched.csv", index=False)
print("\nSaved enriched data to data/cleaned/orders_since_launch_enriched.csv")