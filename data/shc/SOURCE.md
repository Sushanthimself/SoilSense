# Soil Health Card data – source

## Data used: `bengaluru_block_counts.csv`

- **Source:** Soil Health Card nutrient dashboard, Ministry of Agriculture and Farmers Welfare,
  Government of India – https://soilhealth.dac.gov.in/nutrient-dashboard
- **Collected:** 15 December 2026, by hand from the dashboard's Table View (Count mode, Macro-nutrients).
- **Filters:** scheme "Soil Health Card RKVY", cycles 2026-27 and 2025-26, state Karnataka,
  districts Bengaluru Urban and Bengaluru Rural. Each row is one block (taluk).
- **Content:** the number of lab-tested samples in each rating. Measured values are not published.
- **Spelling:** the dashboard writes "DEVANHALLI" and "DODBALLAPUR"; they are stored as Devanahalli and
  Doddaballapur.
- **Known quirk:** Nelamangala 2026-27 phosphorus counts total 822, while the other parameters total
  823. Kept as published.
- Cycle 2026-27 may still be in progress, so re-collecting later can give different counts.

Column order matches the dashboard table: N, P, K, OC (high, medium, low); EC (non-saline, saline);
pH (alkaline, acidic, neutral).

## Rating limits (Soil Health Card)

| | Low | Medium | High |
|---|---|---|---|
| Nitrogen (kg/ha) | < 280 | 280–560 | > 560 |
| Phosphorus (kg/ha) | < 10 | 10–25 | > 25 |
| Potassium (kg/ha) | < 120 | 120–280 | > 280 |
| Organic carbon (%) | < 0.5 | 0.5–0.75 | > 0.75 |

## Per-sample data (not used: paid)

"Soil Health Data: District and Village wise Soil Health Information for Karnataka" on
https://dataful.in/datasets/24072/ has one row per sample (pH and N/P/K in kg/ha, village, GPS;
about 661,000 rows). It needs sign-in and costs ₹999 to download. If obtained, save the CSV as
`data/shc/raw/karnataka.csv` and use `analysis/shc_import.py` + `analysis/validate.py`.
