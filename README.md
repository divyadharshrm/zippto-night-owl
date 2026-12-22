## Live Dashboard

[Open Zippto Night Owl Dashboard](https://zippto-night-owl-kqryqhq44nxs4shradvyqe.streamlit.app)

---
# Zippto Night Owl
### Late-Night Orders: Growth vs Profitability

**AccioJob India AI Open – Round 2 | Data Analyst (Gen AI)**

## Project Overview

Zippto Night Owl analyzes whether late-night food delivery orders generate sustainable profits. The project examines data quality, order economics, customer behaviour, city performance, and a free-delivery experiment.

## Business Objective

Determine whether late-night demand creates profitable growth and recommend actions to improve contribution margin.

## Project Modules

- **M1 – Data Quality:** Duplicate removal, test-order filtering, city standardization, and IST timestamp conversion.
- **M2 – Unit Economics:** Revenue, rider costs, packaging costs, and fixed night-store costs.
- **M3 – Business Questions:** Analysis of 12 business questions using SQL and Python.
- **M4 – Experiment Analysis:** Free-delivery versus control performance, statistical significance, and weekly novelty effect.
- **M5 – Dashboard:** Interactive Streamlit dashboard.
- **M6 – CFO Memo:** Financial findings and business recommendations.
- **M7 – AI Judgment:** AI limitations, validation, and responsible use.

## Key Findings

- Cleaned delivered orders across the dataset: 316,981.
- Delivered orders since launch: 173,726.
- Night order share since launch: 16.89%.
- Night average order value: ₹475.08.
- Day average order value: ₹575.30.
- Night contribution margin per order: -₹25.62.
- Day contribution margin per order: +₹94.88.
- Night repeat rate: 85.72%.
- Free-delivery experiment order-frequency lift: +14.85%.

## Business Recommendation

Avoid a blanket free-delivery rollout. Test minimum basket values, focus on city-level profitability, reduce refunds, and prioritize sustainable contribution margin over order volume.

## Technology Stack

- Python
- Pandas
- DuckDB / SQL
- SciPy
- Streamlit
- Plotly

## Run the Dashboard Locally

Install dependencies:

```bash
pip install pandas streamlit plotly
```

Run:

```bash
python -m streamlit run dashboard.py
```

Open `http://localhost:8501` in your browser.

## Main Deliverables

- `cleaned_data/` – Cleaned datasets and analysis outputs.
- `m1_data_quality.py` – Data quality checks.
- `m2_final.py` – Unit economics.
- `m3_analysis.py` – Business question analysis and SQL outputs.
- `m4_experiment.py` – Experiment analysis.
- `dashboard.py` – Interactive dashboard.
- `m6_cfo_memo.md` – CFO business memo.
- `m7_ai_judgment.md` – AI judgment report.

## Dataset Notes

The supplied dataset contains approximately 340,000 raw order rows across 16 weeks starting 3 August 2026. It includes duplicate records, city spelling variations, mixed UTC and IST timestamps, test orders, and separate negative refund rows.

The original business definitions and cost assumptions are documented in `questions.md`, `cost_sheet.json`, and `cost_rider_by_hour.csv`.

## Important Notes

Experiment fixed-cost allocation is an analytical assumption. Results should be interpreted alongside variable contribution margin and the statistical limitations documented in the analysis.

---

**Project:** Zippto Night Owl  
**Track:** Data Analyst (Gen AI) – Build
