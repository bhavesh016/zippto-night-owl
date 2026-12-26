# 🦉 Zippto Night Owl — Profitability & A/B Experiment Analysis

**India AI Open — Round 2 (Data Analyst Build)**

## Executive Verdict
**Pause free night delivery immediately, shut down or consolidate night operations in Hyderabad & Gurugram, and optimize Bengaluru & Mumbai.**
- **Unit Economics:** Night orders (00:00–04:00 IST) lose **₹21.52/order** (vs **+₹97.17/order** during the day). Variable margin is positive (+₹48.71/order), but fixed night store costs (₹2,300/store/night across 16 stores for 56 nights = ₹20.61L) add **₹70.23/order**.
- **City Divergence:** Hyderabad (**-₹52.14/order**) and Gurugram (**-₹50.65/order**) drive the bulk of losses; Bengaluru (**-₹1.77/order**) is near break-even.
- **A/B Experiment (Novelty Effect):** Free delivery produced a **+14.85% overall lift** in night orders/user (`p < 0.0001`), but week-by-week lift decayed from **+36.6% in Week 1 to -0.03% in Week 8**, while burning **₹24.73/order** in margin with no significant lift in new-user conversion (`p = 0.377`).

## Live Links
- **Live Streamlit Dashboard:** `<PASTE_STREAMLIT_LINK_HERE>`
- **Full Report & 1-Page CFO Memo:** `<PASTE_GOOGLE_DOC_OR_PDF_LINK_HERE>`

## Repository Structure
- `notebooks/clean_data.py` — Data quality audit & cleaning pipeline (UTC→IST, city standardization, cross-system deduplication, test order removal).
- `notebooks/unit_economics.py` — Order-level margin build-up & fixed night store cost allocation.
- `notebooks/run_12_questions.py` & `sql/12_questions.sql` — All 12 business questions executed in DuckDB SQL.
- `notebooks/experiment_analysis.py` — Randomization checks (SRM, city, pre-launch), lift, 95% CIs, and weekly novelty decay.
- `app.py` — Interactive Streamlit dashboard with filters, drill-down, What-If simulator, halo effect, 4-week forecast, and Q&A.
- `report/Zippto_Night_Owl_Report.md` — Complete report including 1-page CFO Memo and AI Judgment.

## How to Run Locally
```bash
pip install -r requirements.txt
streamlit run app.py