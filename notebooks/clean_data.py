import pandas as pd
import os

# 1. Raw data load karo
raw_path = "data/raw/orders.csv"
df = pd.read_csv(raw_path)

print("=== DATA QUALITY AUDIT (BEFORE CLEANING) ===")
print(f"Total raw rows: {len(df):,}")

# Issue 1: UTC timestamps count (Question 11 ka direct answer!)
utc_mask = df["source_system"] == "legacy_pos"
print(f"1. Raw rows with UTC timestamps (legacy_pos): {utc_mask.sum():,}")

# Issue 2: City spellings & trailing spaces fix
standard_cities = {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}
bad_city_count = (~df["city"].isin(standard_cities)).sum()
print(f"2. Rows with non-standard city spellings/spaces: {bad_city_count:,}")

city_map = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
df["city"] = df["city"].str.strip().str.lower().map(city_map)

# Issue 3: Timestamps ko IST mein convert karo
# legacy_pos (UTC) -> IST (+5:30), app -> already IST
utc_ts = pd.to_datetime(df.loc[utc_mask, "created_at"], utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
ist_ts = pd.to_datetime(df.loc[~utc_mask, "created_at"])

df["created_at_ist"] = pd.NaT
df.loc[utc_mask, "created_at_ist"] = utc_ts
df.loc[~utc_mask, "created_at_ist"] = ist_ts

# Issue 4: Duplicates remove karo on (order_id, status)
# 'app' ko prefer karenge agar same order app aur legacy_pos dono mein ho
df = df.sort_values(by=["order_id", "status", "source_system"])  # 'app' comes before 'legacy_pos'
before_dedup = len(df)
df = df.drop_duplicates(subset=["order_id", "status"], keep="first")
dups_removed = before_dedup - len(df)
print(f"3. Duplicate (order_id, status) rows removed: {dups_removed:,}")

# Issue 5: Test orders remove karo
test_count = df["is_test"].sum()
df = df[~df["is_test"]].copy()
print(f"4. Test order rows removed (after dedup): {test_count:,}")

# Helper columns add karo (Night vs Day, Since Launch)
# Night = 00:00 to 04:00 IST (hours 0, 1, 2, 3)
df["order_hour_ist"] = df["created_at_ist"].dt.hour
df["is_night"] = df["order_hour_ist"].isin([0, 1, 2, 3])
df["period"] = df["is_night"].map({True: "Night", False: "Day"})
df["since_launch"] = df["created_at_ist"] >= pd.Timestamp("2026-09-28 00:00:00")

# Delivered aur Refunded ko alag clean files mein save karo
os.makedirs("data/cleaned", exist_ok=True)

delivered_df = df[df["status"] == "DELIVERED"].copy()
refunds_df = df[df["status"] == "REFUNDED"].copy()
cancelled_count = (df["status"] == "CANCELLED").sum()

delivered_df.to_csv("data/cleaned/orders_cleaned.csv", index=False)
refunds_df.to_csv("data/cleaned/refunds_cleaned.csv", index=False)

print("\n=== AFTER CLEANING SUMMARY ===")
print(f"Cancelled orders excluded: {cancelled_count:,}")
print(f"Clean REFUNDED rows saved: {len(refunds_df):,}")
print(f"Clean DELIVERED orders saved: {len(delivered_df):,}")
print("Saved to data/cleaned/orders_cleaned.csv & refunds_cleaned.csv")
