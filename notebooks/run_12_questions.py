import os
import duckdb
import pandas as pd

con = duckdb.connect()

# Views register karo taaki clean SQL likh sakein
con.execute("CREATE VIEW raw_orders AS SELECT * FROM read_csv_auto('data/raw/orders.csv')")
con.execute("CREATE VIEW orders_cleaned AS SELECT * FROM read_csv_auto('data/cleaned/orders_cleaned.csv')")
con.execute("CREATE VIEW refunds_cleaned AS SELECT * FROM read_csv_auto('data/cleaned/refunds_cleaned.csv')")
con.execute("CREATE VIEW stores AS SELECT * FROM read_csv_auto('data/raw/stores.csv')")
con.execute("CREATE VIEW rider_cost AS SELECT * FROM read_csv_auto('data/raw/cost_rider_by_hour.csv')")
con.execute("CREATE VIEW exp AS SELECT * FROM read_csv_auto('data/raw/experiment_assignment.csv')")

queries = {
    "Q1_Delivered_Orders_All_16_Weeks": """
        SELECT COUNT(*) AS delivered_orders
        FROM orders_cleaned;
    """,
    "Q2_Net_GMV_By_City_Since_Launch": """
        SELECT
            o.city,
            ROUND(SUM(o.gmv), 2) AS gross_gmv,
            ROUND(COALESCE(SUM(r.gmv), 0), 2) AS refund_gmv,
            ROUND(SUM(o.gmv) + COALESCE(SUM(r.gmv), 0), 2) AS net_gmv
        FROM orders_cleaned o
        LEFT JOIN refunds_cleaned r
            ON o.order_id = REPLACE(r.order_id, '-R', '')
        WHERE o.since_launch = TRUE
        GROUP BY o.city
        ORDER BY net_gmv DESC;
    """,
    "Q3_Night_Order_Share_Pct": """
        SELECT
            COUNT(*) AS total_orders,
            SUM(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_orders,
            ROUND(100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_share_pct
        FROM orders_cleaned
        WHERE since_launch = TRUE;
    """,
    "Q4_AOV_Night_vs_Day": """
        SELECT
            period,
            ROUND(AVG(gmv), 2) AS aov_gmv
        FROM orders_cleaned
        WHERE since_launch = TRUE
        GROUP BY period;
    """,
    "Q5_On_Time_Pct_Night_vs_Day": """
        SELECT
            period,
            ROUND(100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct
        FROM orders_cleaned
        WHERE since_launch = TRUE
        GROUP BY period;
    """,
    "Q6_Contribution_Margin_Night_vs_Day": """
        WITH base AS (
            SELECT
                o.period,
                o.is_night,
                (0.22 * (o.gmv - o.discount) + o.delivery_fee) - rc.rider_cost_per_order - 7.0 AS cm_before_store
            FROM orders_cleaned o
            LEFT JOIN rider_cost rc ON o.order_hour_ist = rc.hour
            WHERE o.since_launch = TRUE
        ),
        night_fixed AS (
            SELECT COUNT(*) * 56 * 2300.0 AS total_night_store_cost
            FROM stores
            WHERE night_enabled = TRUE
        )
        SELECT
            b.period,
            COUNT(*) AS orders,
            ROUND(
                (SUM(b.cm_before_store) - CASE WHEN b.period = 'Night' THEN (SELECT total_night_store_cost FROM night_fixed) ELSE 0 END)
                / COUNT(*), 2
            ) AS contribution_margin_per_order
        FROM base b
        GROUP BY b.period;
    """,
    "Q7_Worst_City_Night_CM": """
        WITH city_base AS (
            SELECT
                o.city,
                COUNT(*) AS night_orders,
                SUM((0.22 * (o.gmv - o.discount) + o.delivery_fee) - rc.rider_cost_per_order - 7.0) AS total_cm_before_store
            FROM orders_cleaned o
            LEFT JOIN rider_cost rc ON o.order_hour_ist = rc.hour
            WHERE o.since_launch = TRUE AND o.is_night = TRUE
            GROUP BY o.city
        ),
        city_stores AS (
            SELECT city, COUNT(*) AS night_stores
            FROM stores
            WHERE night_enabled = TRUE
            GROUP BY city
        )
        SELECT
            cb.city,
            cb.night_orders,
            ROUND((cb.total_cm_before_store - (cs.night_stores * 56 * 2300.0)) / cb.night_orders, 2) AS night_cm_per_order
        FROM city_base cb
        JOIN city_stores cs ON cb.city = cs.city
        ORDER BY night_cm_per_order ASC;
    """,
    "Q8_Night_Repeat_Rate": """
        WITH cust_night AS (
            SELECT customer_id, COUNT(*) AS night_cnt
            FROM orders_cleaned
            WHERE since_launch = TRUE AND is_night = TRUE
            GROUP BY customer_id
        )
        SELECT
            COUNT(*) AS total_night_customers,
            SUM(CASE WHEN night_cnt >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
            ROUND(100.0 * SUM(CASE WHEN night_cnt >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_rate_pct
        FROM cust_night;
    """,
    "Q9_Refund_Rate_Night_vs_Day": """
        SELECT
            o.period,
            ROUND(SUM(o.gmv), 2) AS total_gmv,
            ROUND(ABS(COALESCE(SUM(r.gmv), 0)), 2) AS refunded_gmv,
            ROUND(100.0 * ABS(COALESCE(SUM(r.gmv), 0)) / SUM(o.gmv), 2) AS refund_rate_pct
        FROM orders_cleaned o
        LEFT JOIN refunds_cleaned r
            ON o.order_id = REPLACE(r.order_id, '-R', '')
        WHERE o.since_launch = TRUE
        GROUP BY o.period;
    """,
    "Q10_Duplicate_Order_Rows_Removed": """
        SELECT
            COUNT(*) - COUNT(DISTINCT (order_id || '|' || status)) AS duplicate_rows_removed
        FROM raw_orders;
    """,
    "Q11_Raw_Rows_With_UTC_Timestamps": """
        SELECT COUNT(*) AS utc_raw_rows
        FROM raw_orders
        WHERE source_system = 'legacy_pos';
    """,
    "Q12_Experiment_Night_Orders_Per_User": """
        WITH user_night AS (
            SELECT
                e.experiment_group,
                e.customer_id,
                COUNT(o.order_id) AS night_orders
            FROM exp e
            LEFT JOIN orders_cleaned o
                ON e.customer_id = o.customer_id
                AND o.since_launch = TRUE
                AND o.is_night = TRUE
            GROUP BY e.experiment_group, e.customer_id
        ),
        grp AS (
            SELECT
                experiment_group,
                COUNT(*) AS assigned_users,
                SUM(night_orders) AS total_night_orders,
                AVG(night_orders) AS night_orders_per_user
            FROM user_night
            GROUP BY experiment_group
        )
        SELECT
            experiment_group,
            assigned_users,
            total_night_orders,
            ROUND(night_orders_per_user, 4) AS night_orders_per_user,
            ROUND(100.0 * (night_orders_per_user - (SELECT night_orders_per_user FROM grp WHERE experiment_group = 'control'))
                  / (SELECT night_orders_per_user FROM grp WHERE experiment_group = 'control'), 2) AS lift_vs_control_pct
        FROM grp;
    """
}

os.makedirs("sql", exist_ok=True)
os.makedirs("report", exist_ok=True)

sql_file_lines = ["-- Zippto Night Owl: 12 Business Questions (DuckDB SQL)\n"]

for name, q in queries.items():
    print(f"\n=== {name} ===")
    res = con.execute(q).df()
    print(res.to_string(index=False))
    sql_file_lines.append(f"-- {name}\n{q.strip()}\n")

with open("sql/12_questions.sql", "w", encoding="utf-8") as f:
    f.write("\n".join(sql_file_lines))

print("\nAll 12 SQL queries saved to sql/12_questions.sql!")