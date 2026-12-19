# Validation study – Soil Health Card lab data (block-level rating counts)

Data: `bengaluru_block_counts.csv`, from the official Soil Health Card nutrient dashboard. 9 blocks (taluks) of Bengaluru Urban and Bengaluru Rural; 4,079 lab-tested samples in cycle 2026-27 (8,773 over 2 cycles). The dashboard reports how many samples fall in each rating, not the measured values.

## Ratings by block, cycle 2026-27

Share of samples in each rating (Low / Medium / High; pH: Acidic / Neutral / Alkaline).

| Block | District | Samples | Nitrogen | Phosphorus | Potassium | Organic carbon | pH |
|---|---|---|---|---|---|---|---|
| Anekal | Bengaluru Urban | 157 | H 0 / M 0 / L 100 | H 62 / M 36 / L 3 | H 7 / M 52 / L 41 | H 0 / M 4 / L 96 | Ac 32 / N 68 / Al 0 |
| Bengaluru East | Bengaluru Urban | 154 | H 0 / M 3 / L 97 | H 6 / M 61 / L 32 | H 54 / M 25 / L 21 | H 4 / M 22 / L 74 | Ac 6 / N 94 / Al 0 |
| Bengaluru North | Bengaluru Urban | 293 | H 0 / M 7 / L 93 | H 36 / M 9 / L 56 | H 64 / M 31 / L 4 | H 8 / M 5 / L 87 | Ac 5 / N 95 / Al 0 |
| Bengaluru South | Bengaluru Urban | 210 | H 0 / M 1 / L 99 | H 30 / M 30 / L 40 | H 21 / M 72 / L 6 | H 1 / M 5 / L 93 | Ac 27 / N 73 / Al 0 |
| Yelahanka | Bengaluru Urban | 206 | H 0 / M 0 / L 100 | H 76 / M 21 / L 3 | H 25 / M 73 / L 2 | H 0 / M 3 / L 97 | Ac 59 / N 41 / Al 0 |
| Devanahalli | Bengaluru Rural | 596 | H 0 / M 0 / L 100 | H 73 / M 8 / L 18 | H 30 / M 45 / L 24 | H 0 / M 1 / L 99 | Ac 25 / N 75 / Al 0 |
| Doddaballapur | Bengaluru Rural | 961 | H 0 / M 2 / L 98 | H 44 / M 48 / L 8 | H 18 / M 73 / L 9 | H 2 / M 16 / L 82 | Ac 19 / N 81 / Al 0 |
| Hoskote | Bengaluru Rural | 679 | H 0 / M 1 / L 99 | H 49 / M 35 / L 16 | H 27 / M 43 / L 31 | H 1 / M 5 / L 94 | Ac 23 / N 77 / Al 0 |
| Nelamangala | Bengaluru Rural | 823 | H 0 / M 3 / L 96 | H 41 / M 38 / L 21 | H 21 / M 58 / L 21 | H 4 / M 13 / L 82 | Ac 38 / N 62 / Al 0 |

## 1. Do the sites really differ?

Chi-square test of independence (block × rating). Cramér's V measures how strongly the rating depends on the block (below 0.1 negligible, 0.1–0.2 weak, 0.2–0.3 moderate, above 0.3 strong).

| Parameter | Chi-square | df | p-value | Cramér's V | Strength | Cramér's V previous cycle |
|---|---|---|---|---|---|---|
| Nitrogen | 84.0 | 16 | < 0.0001 | 0.10 | weak | 0.24 |
| Phosphorus | 886.7 | 16 | < 0.0001 | 0.33 | strong | 0.22 |
| Potassium | 667.6 | 16 | < 0.0001 | 0.29 | moderate | 0.25 |
| Organic carbon | 260.9 | 16 | < 0.0001 | 0.18 | weak | 0.23 |
| pH | 309.5 | 16 | < 0.0001 | 0.19 | weak | 0.30 |

**Finding:** 5 of 5 parameters differ significantly between blocks (p < 0.05). The block matters most for phosphorus (V = 0.33, strong) and least for nitrogen (V = 0.10, weak). With thousands of samples even small differences are significant, so the effect size is the better guide to how much location matters.

## 2. Does one sample represent its site?

Share of samples whose rating equals the block's most common rating, i.e. the chance that one randomly chosen sample gives the block's typical rating.

| Block | Nitrogen | Phosphorus | Potassium | Organic carbon | pH |
|---|---|---|---|---|---|
| Anekal | 100 % (low) | 62 % (high) | 52 % (medium) | 96 % (low) | 68 % (neutral) |
| Bengaluru East | 97 % (low) | 61 % (medium) | 54 % (high) | 74 % (low) | 94 % (neutral) |
| Bengaluru North | 93 % (low) | 56 % (low) | 64 % (high) | 87 % (low) | 95 % (neutral) |
| Bengaluru South | 99 % (low) | 40 % (low) | 72 % (medium) | 93 % (low) | 73 % (neutral) |
| Yelahanka | 100 % (low) | 76 % (high) | 73 % (medium) | 97 % (low) | 59 % (acidic) |
| Devanahalli | 100 % (low) | 73 % (high) | 45 % (medium) | 99 % (low) | 75 % (neutral) |
| Doddaballapur | 98 % (low) | 48 % (medium) | 73 % (medium) | 82 % (low) | 81 % (neutral) |
| Hoskote | 99 % (low) | 49 % (high) | 43 % (medium) | 94 % (low) | 77 % (neutral) |
| Nelamangala | 96 % (low) | 41 % (high) | 58 % (medium) | 82 % (low) | 62 % (neutral) |

**Finding:** nitrogen is so uniform (at least 90 % of samples share the block's rating everywhere) that one sample is enough; for other parameters a single sample can easily mislead: at worst (Bengaluru South, phosphorus) only 40 % of samples give the block's usual rating.

## 3. How many samples does a site need?

Smallest number of random samples whose most common rating matches the block's in 95 % of simulated draws. "> 200" means the block's ratings are so evenly split that even 200 samples are not reliably enough.

| Block | Nitrogen | Phosphorus | Potassium | Organic carbon | pH |
|---|---|---|---|---|---|
| Anekal | 1 | 50 | > 200 | 1 | 30 |
| Bengaluru East | 1 | 40 | 30 | 10 | 1 |
| Bengaluru North | 3 | 75 | 30 | 5 | 3 |
| Bengaluru South | 1 | > 200 | 10 | 3 | 15 |
| Yelahanka | 1 | 10 | 15 | 1 | 100 |
| Devanahalli | 1 | 10 | 100 | 1 | 15 |
| Doddaballapur | 1 | > 200 | 10 | 5 | 7 |
| Hoskote | 1 | 150 | 150 | 3 | 15 |
| Nelamangala | 1 | > 200 | 20 | 5 | 75 |

- **Nitrogen:** median block needs 1; range 1 to 3
- **Phosphorus:** median block needs 75; range 10 to > 200
- **Potassium:** median block needs 30; range 10 to > 200
- **Organic carbon:** median block needs 3; range 1 to 10
- **pH:** median block needs 15; range 1 to 100

**Finding:** the number of readings a site needs depends on how mixed its soil is. The sensor-based method in this project should take several readings per site, and more where the ratings are split.

## 4. Is the pattern stable from year to year?

Comparison of cycle 2025-26 with 2026-27 for the same 9 blocks: how many blocks keep the same most common rating, and the correlation (r) between the two years of each block's share of the least favourable rating.

| Parameter | Same most common rating | Share compared | Blocks where it rose | r between years |
|---|---|---|---|---|
| Nitrogen | 9 of 9 | % low | 6 of 9 | -0.30 |
| Phosphorus | 4 of 9 | % low | 4 of 9 | 0.47 |
| Potassium | 4 of 9 | % low | 4 of 9 | 0.34 |
| Organic carbon | 9 of 9 | % low | 5 of 9 | 0.22 |
| pH | 8 of 9 | % acidic | 7 of 9 | 0.44 |

**Finding:** the most common rating stays the same in at least three quarters of blocks for nitrogen, organic carbon, pH. Where r is low, the ranking of blocks changes between years, partly because different fields are sampled each cycle. The share of acidic samples for pH rose in 7 of 9 blocks; whether this is a real trend or a sampling difference needs more cycles to tell.

## Limitations

- The free dashboard gives rating counts, not measured values, so averages, spreads and a sensor-error simulation are not possible with this data.
- A block (taluk) is a large area; fields within it can differ a lot.
- Cycle 2026-27 may still be in progress; its counts can change.
- Different farmers' fields are sampled in each cycle, so year-to-year changes mix real change with sampling differences.
- One published row is internally inconsistent (Nelamangala 2026-27: phosphorus counts total 822, other parameters 823); it is used as published.
