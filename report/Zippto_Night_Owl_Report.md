# Zippto Night Owl: Are Late-Night Orders Making or Losing Money?
**India AI Open — Round 2 (Data Analyst Build)**

---

## 1. CFO Executive Memo (1-Page Decision Brief) [M6]

**To:** Chief Financial Officer, Zippto  
**Date:** December 2026  
**Recommendation:** **PAUSE free night delivery immediately, SHUT DOWN night operations in Hyderabad & Gurugram, and OPTIMIZE Bengaluru & Mumbai.**

### 3 Pieces of Evidence
1. **Night Operations Burn Cash (-₹21.52/order vs +₹97.17/order in Day):**  
   While night orders generate a positive variable margin of **+₹48.71/order** (after 22% goods margin, delivery fee, ₹58 rider cost, and ₹7 packaging), the fixed night store cost (**₹2,300/store/night × 16 stores × 56 nights = ₹20.61L**) adds **₹70.23/order**, pushing overall night contribution margin to **-₹21.52/order**.
2. **Severe City-Level Divergence:**  
   **Hyderabad (-₹52.14/order)** and **Gurugram (-₹50.65/order)** account for the bulk of losses due to low night volume (~5,100 orders each across 4 stores). Conversely, **Bengaluru (-₹1.77/order)** is near break-even and **Mumbai (-₹9.41/order)** is recoverable with modest order density or fee adjustments.
3. **Free Delivery Does NOT Build a Habit (Novelty Decay):**  
   Although the `free_delivery` experiment showed a **+14.85% overall lift** in night orders/user (`p < 0.0001`), week-by-week analysis reveals a classic **novelty effect**: lift decayed from **+36.6% in Week 1 to -0.03% in Week 8**. Meanwhile, free delivery did not increase new-user conversion (`21.53%` vs `21.18%`, `p = 0.377`) and destroyed **₹24.73/order** in contribution margin.

### Key Risks & Mitigations
- **Risk 1 (Power-User Churn):** Night users have an **85.72% repeat rate** and also order frequently during the day. *Mitigation:* Keep night delivery active in Bengaluru & Mumbai with a ₹20–₹25 delivery fee or minimum order value (MOV ₹499+) instead of a blanket shutdown.
- **Risk 2 (Store Consolidation):** Closing all night stores in Hyderabad/Gurugram may cede market share. *Mitigation:* Alternatively, consolidate from 4 night stores to 1–2 high-density hub stores per city to cut fixed costs by 50–75%.

---

## 2. Data Quality Audit & Cleaning Log [M1]

| # | Planted Issue | Raw Rows Affected | Fix Applied |
| :--- | :--- | :---: | :--- |
| 1 | **UTC vs IST Timestamps Mixed** (`legacy_pos` in UTC, `app` in IST) | 102,224 | Converted `legacy_pos` timestamps from UTC to `Asia/Kolkata` (+05:30) before classifying Night (`00:00–04:00 IST`) vs Day. |
| 2 | **Non-Standard City Spellings & Spaces** (`BLR`, `Bangalore`, `bengaluru `, `Bombay`, `Gurgaon`, `Hyd`, etc.) | 102,359 | Stripped whitespace, lowercased, and mapped all variants to 4 canonical cities: Bengaluru, Mumbai, Gurugram, Hyderabad. |
| 3 | **Cross-System Duplicate Orders** (same `order_id` + `status` logged in both `app` and `legacy_pos`) | 3,702 | Deduplicated on `(order_id, status)`, prioritizing `app` records. *(Note: exact row deduplication only caught 1,133 rows.)* |
| 4 | **Test Orders** (`is_test == True`) | 917 raw (900 post-dedup) | Excluded all test orders from analysis. |
| 5 | **Refunds as Negative Rows with `-R` Suffix** & **Cancelled Orders** | 10,005 clean refunds; 8,661 cancelled | Separated `REFUNDED` rows into `refunds_cleaned.csv` and stripped `-R` from `order_id` when joining to `DELIVERED` orders. Excluded `CANCELLED` rows. |

- **Before Cleaning:** `340,249` raw rows  
- **After Cleaning:** `316,981` clean `DELIVERED` orders (all 16 weeks) | `173,726` since launch (28 Sep 2026)

---

## 3. Unit Economics & Margin Build-Up [M2]

**Formula:**  
`Net Revenue = 0.22 × (GMV - Discount) + Delivery Fee`  
`CM Before Store = Net Revenue - Rider Cost (by hour) - Packaging (₹7)`  
`Night Store Cost = 16 night-enabled stores × 56 nights × ₹2,300 = ₹20,60,800`

| Period | Orders (Since Launch) | Avg GMV | Avg Net Rev | Rider Cost | Packaging | Store Cost / Order | Final CM / Order |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Day (04:00–24:00)** | 144,383 | ₹575.30 | ₹138.94 | ₹34.77 | ₹7.00 | ₹0.00 | **+₹97.17** |
| **Night (00:00–04:00)** | 29,343 | ₹475.08 | ₹113.71 | ₹58.00 | ₹7.00 | ₹70.23 | **-₹21.52** |

**Night Margin by City (4 night-enabled stores each):**
- **Bengaluru:** 10,070 orders | Store cost/order: ₹51.16 | **Final CM: -₹1.77**
- **Mumbai:** 8,973 orders | Store cost/order: ₹57.42 | **Final CM: -₹9.41**
- **Gurugram:** 5,239 orders | Store cost/order: ₹98.34 | **Final CM: -₹50.65**
- **Hyderabad:** 5,061 orders | Store cost/order: ₹101.80 | **Final CM: -₹52.14**

---

## 4. The 12 Business Questions [M3]
*(Full formatted queries are also saved in `sql/12_questions.sql`.)*

| # | Question | Answer | DuckDB SQL Query |
| :---: | :--- | :--- | :--- |
| 1 | Delivered orders after cleaning (all 16 weeks) | **316,981** | `SELECT COUNT(*) FROM orders_cleaned;` |
| 2 | Net GMV (GMV minus refunds) by city since launch, ranked | **1. Bengaluru:** ₹3,21,23,771.74<br>**2. Mumbai:** ₹2,91,64,027.49<br>**3. Gurugram:** ₹1,70,17,372.66<br>**4. Hyderabad:** ₹1,68,15,852.52 | `SELECT o.city, ROUND(SUM(o.gmv) + COALESCE(SUM(r.gmv),0), 2) AS net_gmv FROM orders_cleaned o LEFT JOIN refunds_cleaned r ON o.order_id = REPLACE(r.order_id,'-R','') WHERE o.since_launch = TRUE GROUP BY o.city ORDER BY net_gmv DESC;` |
| 3 | Share of orders since launch that are night orders (%) | **16.89%** (29,343 / 173,726) | `SELECT ROUND(100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_share_pct FROM orders_cleaned WHERE since_launch = TRUE;` |
| 4 | Average Order Value (GMV) of night and day orders since launch | **Night:** ₹475.08<br>**Day:** ₹575.30 | `SELECT period, ROUND(AVG(gmv), 2) AS aov_gmv FROM orders_cleaned WHERE since_launch = TRUE GROUP BY period;` |
| 5 | On-time % (delivered within promised minutes) since launch | **Night:** 80.31%<br>**Day:** 66.58% | `SELECT period, ROUND(100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct FROM orders_cleaned WHERE since_launch = TRUE GROUP BY period;` |
| 6 | Contribution margin per order (night vs day) since launch | **Night:** -₹21.52<br>**Day:** +₹97.17 | `WITH base AS (SELECT o.period, (0.22*(o.gmv-o.discount)+o.delivery_fee)-rc.rider_cost_per_order-7.0 AS cm FROM orders_cleaned o LEFT JOIN rider_cost rc ON o.order_hour_ist=rc.hour WHERE o.since_launch=TRUE), nf AS (SELECT COUNT(*)*56*2300.0 AS sc FROM stores WHERE night_enabled=TRUE) SELECT period, ROUND((SUM(cm)-CASE WHEN period='Night' THEN (SELECT sc FROM nf) ELSE 0 END)/COUNT(*),2) FROM base GROUP BY period;` |
| 7 | City with the most negative contribution margin per night order | **Hyderabad** (-₹52.14/order) | `WITH cb AS (SELECT o.city, COUNT(*) AS n, SUM((0.22*(o.gmv-o.discount)+o.delivery_fee)-rc.rider_cost_per_order-7.0) AS cm FROM orders_cleaned o LEFT JOIN rider_cost rc ON o.order_hour_ist=rc.hour WHERE o.since_launch=TRUE AND o.is_night=TRUE GROUP BY o.city), cs AS (SELECT city, COUNT(*) AS s FROM stores WHERE night_enabled=TRUE GROUP BY city) SELECT cb.city, ROUND((cb.cm - cs.s*56*2300.0)/cb.n, 2) AS night_cm FROM cb JOIN cs ON cb.city=cs.city ORDER BY night_cm ASC;` |
| 8 | Night repeat rate (% of night customers with 2+ night orders) | **85.72%** (7,687 / 8,968) | `WITH cn AS (SELECT customer_id, COUNT(*) AS c FROM orders_cleaned WHERE since_launch=TRUE AND is_night=TRUE GROUP BY customer_id) SELECT ROUND(100.0*SUM(CASE WHEN c>=2 THEN 1 ELSE 0 END)/COUNT(*),2) FROM cn;` |
| 9 | Refund rate (refunded GMV as % of GMV) since launch | **Night:** 2.72%<br>**Day:** 1.81% | `SELECT o.period, ROUND(100.0*ABS(COALESCE(SUM(r.gmv),0))/SUM(o.gmv),2) AS refund_rate_pct FROM orders_cleaned o LEFT JOIN refunds_cleaned r ON o.order_id=REPLACE(r.order_id,'-R','') WHERE o.since_launch=TRUE GROUP BY o.period;` |
| 10 | Duplicate order rows removed | **3,702** | `SELECT COUNT(*) - COUNT(DISTINCT (order_id \|\| '\|' \|\| status)) AS dups_removed FROM raw_orders;` |
| 11 | Raw rows with timestamps in UTC | **102,224** | `SELECT COUNT(*) AS utc_raw_rows FROM raw_orders WHERE source_system = 'legacy_pos';` |
| 12 | Experiment: night orders/assigned user (free delivery vs control) & % lift | **Free Delivery:** 0.7467<br>**Control:** 0.6501<br>**Lift:** +14.85% | `WITH un AS (SELECT e.experiment_group, e.customer_id, COUNT(o.order_id) AS n FROM exp e LEFT JOIN orders_cleaned o ON e.customer_id=o.customer_id AND o.since_launch=TRUE AND o.is_night=TRUE GROUP BY 1,2), g AS (SELECT experiment_group, AVG(n) AS avg_n FROM un GROUP BY 1) SELECT experiment_group, ROUND(avg_n,4), ROUND(100.0*(avg_n-(SELECT avg_n FROM g WHERE experiment_group='control'))/(SELECT avg_n FROM g WHERE experiment_group='control'),2) AS lift_pct FROM g;` |

## 5. A/B Experiment Readout [M4]

- **Randomization Checks:** Passed cleanly — SRM (`21,098` vs `20,902`, `p = 0.3389`), City balance (`p = 0.4925`), Pre-launch order frequency (`3.408` vs `3.414`, `p = 0.8257`).
- **Core Metrics:**
  - **Night Conversion Rate:** `21.53%` vs `21.18%` (Lift: `+1.67%`, 95% CI: `[-0.43%, +1.14%]`, `p = 0.377` — **Not Significant**)
  - **Night Orders / Assigned User:** `0.7467` vs `0.6501` (Lift: `+14.85%`, 95% CI: `[+0.0670, +0.1262]`, `p = 1.66e-10` — **Significant**)
  - **Night AOV (GMV):** `₹475.54` vs `₹474.54` (Lift: `+0.21%`, `p = 0.707` — **Not Significant**)
  - **Night CM (Before Store) / Order:** `₹37.26` vs `₹61.99` (Diff: `-₹24.73`, `p < 1e-100` — **Significant Loss**)
- **Novelty Effect:** Weekly lift fell steadily from **+36.57% (Week 1)** → **+27.19% (Week 2)** → **+12.05% (Week 3)** → **+7.47% (Week 7)** → **-0.03% (Week 8)**.

---

## 6. AI Judgment [M7]

- **Where AI Helped:** Accelerated boilerplate setup for DuckDB SQL queries, statistical testing (`scipy.stats`), and Streamlit/Plotly dashboard scaffolding.
- **How I Verified It:** Cross-checked Python/Pandas outputs against independent DuckDB SQL queries, verified row counts at every cleaning stage, and inspected raw edge cases manually.
- **One Place AI Was Wrong:** In the initial SQL join between `orders_cleaned` and `refunds_cleaned`, AI generated a direct join (`o.order_id = r.order_id`), which returned **₹0 in refunds**. Manual inspection of raw `REFUNDED` rows revealed that refund `order_id`s carry a **`-R` suffix** (e.g., `O0306630-R`). Fixing the join to `REPLACE(r.order_id, '-R', '')` recovered **5,677 matched refunds** and corrected Q2 (Net GMV) and Q9 (Refund Rate).