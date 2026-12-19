# SoilSense: Low-Cost Sensor Testing of Soil pH and NPK, Validated with Soil Health Card Data from Bengaluru

**EVS Project – Review 1**
Department of Computer Science and Engineering, BMS Institute of Technology and Management, 2026-27

| Name | USN |
|---|---|
| Advaith Badam | 1TD24CS015 |
| Gunjan Sharma | 1TD24CS082 |
| Lahari S R Gupta | 1TD24CS127 |
| Sushant Singh Kandari | 1TD24CS303 |

Under the guidance of **Dr. Basavaraj GN**, Associate Professor, Dept. of CSE

---

## 1. Introduction

- Soil is an essential natural resource that supports plant growth and agricultural productivity.
- Soil fertility depends on important parameters such as pH and the availability of nutrients.
- Nitrogen (N), Phosphorus (P) and Potassium (K) are the three primary macronutrients required for healthy plant growth.
- Soil properties can vary significantly from one geographical location to another.
- Traditional soil testing generally involves laboratory analysis, which can be time-consuming and resource-intensive.
- This project measures and compares soil pH and NPK nutrient levels across different locations using a sensor-based approach.

## 2. Problem Statement

Soil pH and nutrient levels vary across different locations, but obtaining a simple and comparative
assessment of these properties can require laboratory-based testing and resources.

## 3. Objectives

1. To measure the pH and Nitrogen, Phosphorus and Potassium (NPK) content of soil samples collected from different locations.
2. To compare and analyse the soil properties across the selected locations.
3. To represent and interpret the collected measurements using graphs and tables.
4. To validate the approach with government lab data: test whether soil properties really differ
   between sites, find how many samples a site needs, and check whether the pattern is stable over time.

## 4. Literature Survey

| Ref. / Study | Problem addressed | Method / approach | Key advantage | Limitation |
|---|---|---|---|---|
| Fathima et al. (2026), *An Embedded IoT-Based System for Real-Time NPK Soil Quality Monitoring in Precision Agriculture* | Conventional soil testing can be slow and difficult to access for real-time farm decisions. | JXCT NPK sensor, pH electrode and temperature sensor connected to an Arduino-based IoT monitoring unit. | Integrates pH and NPK monitoring with real-time embedded data acquisition. | Depends on sensor calibration and field validation for reliable readings. |
| Kumar et al. (2024), *Monitoring of Soil Nutrients Using Soil NPK Sensor and Arduino* | Farmers need convenient access to soil NPK measurements instead of relying only on laboratory testing. | Soil NPK probe interfaced with Arduino and an OLED display showing N, P and K readings. | Simple, low-cost Arduino-based real-time nutrient display. | Focuses on NPK display; broad multi-site accuracy validation is not established. |
| Chandniha et al. (2024), *Estimation of Soil Nitrogen, Phosphorus and Potassium Using IoT Based Sensor* | Soil nutrient levels vary spatially and need to be assessed across locations. | Arduino-based NPK sensing at different locations, with spatial analysis using ArcGIS and inverse distance weighting (IDW). | Combines field nutrient readings with spatial visualisation of nutrient variability. | Spatial estimates depend on sampled locations and interpolation; findings are specific to the study area. |
| Zhang et al. (2023), *A Low-Cost Portable System for On-Site Detection of Soil pH and Potassium Levels Using 3D Printed Sensors* | Need for a portable, affordable system to measure soil pH and potassium in the field. | Portable sensor system using 3D-printed electrochemical sensors for pH and potassium. | Portable, low-cost and suitable for on-site soil analysis. | Limited to pH and potassium; nitrogen and phosphorus are not measured. |
| Fiedler et al. (2024), *The Effect of Soil Moisture Content and Soil Texture on Fast In Situ pH Measurements with Two Types of Robust Ion-Selective Electrodes* | Soil moisture and texture can affect the accuracy and stability of electronic pH measurements. | Evaluated two ion-selective electrodes for in-situ soil pH under varying moisture and texture. | Shows the influence of environmental factors on sensor readings and improves reliability. | Focused only on pH; did not cover N, P and K. |
| Bauer et al. (2024), *Validation of a Sensor-System for Real-Time Measurement of Mineralized Nitrogen in Soils* | Real-time measurement of mineralised nitrogen is challenging and needs validation against lab methods. | Developed and validated a sensor system for real-time nitrogen measurement against standard laboratory analysis. | Real-time nutrient monitoring with good agreement to laboratory results. | Limited to nitrogen; P and K not measured, and further field testing is required. |

## 5. Existing System

- Soil samples are collected from different locations and sent to laboratories.
- Laboratory methods determine soil pH and nutrient concentrations.
- Results are obtained after sample preparation and chemical analysis.
- Testing can be expensive, time-consuming and dependent on laboratory facilities.
- Comparing soil properties across multiple locations requires manual organisation and analysis of results.

**Limitations**

- Time-consuming sample collection and laboratory testing.
- Requires specialised equipment and trained personnel.
- Delayed availability of soil analysis results.
- Difficult to take frequent measurements across multiple locations.
- Limited convenience for quick comparative analysis.

## 6. Proposed System

- A sensor-based system measures soil pH and NPK nutrient levels.
- Soil samples are collected from selected locations.
- A pH sensor and an NPK sensor provide soil parameter readings.
- An Arduino microcontroller processes the sensor data.
- Readings are recorded and organised for analysis.
- Graphs and tables compare soil characteristics across sites.
- Until the sensors are available, real laboratory results from the Government of India Soil Health
  Card (SHC) scheme are used for the site comparison and the validation study (section 11).

**Advantages**

- Faster collection of soil parameter readings.
- Simple and cost-effective monitoring approach.
- Comparative analysis of soil properties across locations.
- Better understanding of variations in soil fertility.
- Organised data representation through graphs and tables.

## 7. Proposed Methodology

| Step | What is done |
|---|---|
| 1. Site selection | Identify the locations to sample and give each a unique ID. |
| 2. Soil sample collection | Collect samples; label and store them separately to avoid mixing. |
| 3. Sensor measurement | Insert the pH sensor into the prepared sample; use the NPK sensor for N, P and K; record the readings. |
| 4. Arduino processing | Connect the sensors to the Arduino, read and process their outputs, show the values on the LCD. |
| 5. Data recording | Store pH and NPK readings for each location in a structured table. |
| 6. Comparative analysis | Compare locations and generate graphs and tables showing the variations. |
| 7. Validation | Test the site differences statistically on SHC lab data, estimate samples needed per site, and compare two survey cycles (section 11). |

## 8. System Architecture

```
Soil Sample ─► Sensor Measurement ─► Arduino ─► Data ─► Comparative ─► Visualisation
Collection       (pH & NPK)          Processing  Recording  Analysis      (Graphs & Tables)

 INPUT                     SYSTEM SETUP                                  OUTPUT
┌──────────────┐   ┌───────────────────────────────────────────┐   ┌──────────────────────────┐
│ Soil samples │──►│ Soil pH sensor ─┐            ┌─► LCD display │──►│ Recorded pH & NPK values │
│ (different   │   │                 ├─► Arduino ─┤  (real time)  │   │ Graphs (site comparison) │
│  sites)      │   │ Soil NPK sensor ┘    Uno     └─► Serial      │   │ Soil health assessment   │
└──────────────┘   │  (N, P, K)                     monitor (log) │   │ (variations & insights)  │
                   └───────────────────────────────────────────┘   └──────────────────────────┘
```

Implementation in this repository:

- `firmware/soil_tester/soil_tester.ino` – reads the analog pH sensor and the RS485 (Modbus RTU) NPK sensor, averages readings, shows them on a 16x2 I2C LCD and prints CSV over serial.
- `analysis/log_serial.py` – logs the serial CSV to a dated file.
- `analysis/analyze.py` – per-site averages, pH class, N/P/K ratings, summary CSV and comparison chart.
- `dashboard/index.html` – browser view of any readings CSV.

## 9. Tools and Technologies

**Hardware**

- Arduino Uno – microcontroller for processing sensor data.
- Soil pH sensor – measures acidity or alkalinity of soil.
- Soil NPK sensor – measures nitrogen, phosphorus and potassium.
- RS485 interface module – connects the NPK sensor to the Arduino.
- LCD display – shows the measured parameters.
- Jumper wires and power supply.
- Soil samples from different locations.

**Software**

- Arduino IDE, Embedded C/C++, Serial Monitor.
- Microsoft Excel (opens the generated summary CSV) and Python scripts for tables and graphs.
- Python analysis scripts: `validate_counts.py` (validation study on SHC block counts),
  `analyze.py` (site comparison of sensor readings), `validate.py` and `shc_import.py` (for per-sample
  data, if obtained); `dashboard/index.html` for an interactive view.

## 10. Illustrative Results

The Review 1 slides show illustrative values (not yet field measurements):

| Crop / sample site | pH | N (mg/kg) | P (mg/kg) | K (mg/kg) |
|---|---|---|---|---|
| Rice | 6.2 | 45 | 18 | 110 |
| Maize | 6.5 | 52 | 22 | 135 |
| Tomato | 6.8 | 60 | 28 | 160 |
| Spinach | 6.4 | 70 | 25 | 145 |

Run `python3 analysis/analyze.py data/sample_readings_illustrative.csv` to reproduce the comparison
chart and summary table from these values.

## 11. Validation Study on Soil Health Card Lab Data

Sensors are not available yet, so the project's central assumption, "soil properties vary between
locations", is tested on official laboratory results. The study also works out what that means for the
sensor-based method.

### 11.1 Data source

- **Source:** official Soil Health Card nutrient dashboard, Ministry of Agriculture and Farmers Welfare
  (soilhealth.dac.gov.in/nutrient-dashboard), Table View, collected on 15 December 2026.
- **Sites:** the 9 blocks (taluks) of Bengaluru Urban (Anekal, Bengaluru East, Bengaluru North,
  Bengaluru South, Yelahanka) and Bengaluru Rural (Devanahalli, Doddaballapur, Hoskote, Nelamangala).
- **Cycles:** 2026-27 (4,079 samples) and 2025-26 (4,694 samples); 8,773 lab-tested samples in total.
- **What is published:** for each block, how many samples were rated Low / Medium / High
  (pH: Acidic / Neutral / Alkaline). Measured values are not published free of charge.
- **Rating limits:** N Low < 280, High > 560 kg/ha; P Low < 10, High > 25 kg/ha; K Low < 120,
  High > 280 kg/ha; organic carbon Low < 0.5 %, High > 0.75 %.
- **Data file:** `data/shc/bengaluru_block_counts.csv`; analysis: `analysis/validate_counts.py`.

### 11.2 Questions and methods

| Question | Method |
|---|---|
| Do the sites really differ? | Chi-square test of independence (block × rating) for each parameter; Cramér's V for effect size |
| Does one sample represent a site? | Share of samples whose rating equals the block's most common rating |
| How many samples does a site need? | Simulation: smallest number of random samples whose most common rating matches the block's in 95 % of 2,000 draws |
| Is the pattern stable over time? | Compare 2025-26 with 2026-27 block by block |

### 11.3 Results (cycle 2026-27)

**Soil status.** 98 % of samples are low in nitrogen and most are low in organic carbon in every block.
Phosphorus and potassium vary much more: for example, 62 % of Anekal samples are high in phosphorus,
but 56 % of Bengaluru North samples are low. pH is mostly neutral, but Yelahanka is 59 % acidic.
(Chart: `analysis/output/block_ratings.png`.)

**1. Do the sites differ?** Yes, for all five parameters (chi-square, p < 0.0001). The effect is
strong for phosphorus (V = 0.33), moderate for potassium (0.29), and weak for pH (0.19),
organic carbon (0.18) and nitrogen (0.10). With thousands of samples even small differences are
significant, so the effect size shows how much location really matters.

| Parameter | Chi-square (df 16) | Cramér's V | Strength |
|---|---|---|---|
| Nitrogen | 84.0 | 0.10 | weak |
| Phosphorus | 886.7 | 0.33 | strong |
| Potassium | 667.6 | 0.29 | moderate |
| Organic carbon | 260.9 | 0.18 | weak |
| pH | 309.5 | 0.19 | weak |

**2. Does one sample represent a site?** For nitrogen, yes: at least 93 % of samples in every block
share the block's rating. For phosphorus and potassium, no: in Bengaluru South only 40 % of samples
have the block's most common phosphorus rating, and in Hoskote only 43 % for potassium.

**3. How many samples does a site need?** To get the block's most common rating right 95 % of the
time, the median block needs about 1 sample for nitrogen, 3 for organic carbon, 15 for pH, 30 for
potassium and 75 for phosphorus. In blocks with evenly split ratings, even 200 samples are not
reliably enough. So the sensor method must take many readings per site, and phosphorus/potassium
results from a few readings should be treated with caution.

**4. Is the pattern stable?** The most common rating stayed the same in all 9 blocks for nitrogen and
organic carbon and in 8 of 9 for pH, but only in 4 of 9 for phosphorus and potassium. The share of
acidic samples rose in 7 of 9 blocks between 2025-26 and 2026-27; more cycles are needed to tell a real
trend from sampling differences. (Chart: `analysis/output/year_stability.png`.)

The full tables are in `analysis/output/validation_report.md`.

### 11.4 Implications for the proposed sensor system

- The comparison across sites is meaningful: location matters most for phosphorus and potassium.
- Nitrogen deficiency is so widespread here that even a few readings will show it reliably.
- For phosphorus, potassium and pH, a site needs many readings (tens, not one or two), spread across
  the site, and their average or most common rating should be reported.

### 11.5 Limitations

- The free dashboard publishes rating counts, not measured values, so site averages, spreads and a
  sensor-accuracy simulation are not possible with this data. (`analysis/validate.py` does these if
  per-sample data becomes available.)
- A block (taluk) is a large area; fields within it can differ a lot.
- Cycle 2026-27 may still be in progress, so its counts can change.
- Different farmers' fields are sampled each cycle, so year-to-year changes mix real change with
  sampling differences.
- One published row is inconsistent (Nelamangala 2026-27: phosphorus totals 822 samples, other
  parameters 823); it is used as published.
- The team's own measurements are not included yet; `validate.py --field` can compare them with lab
  data once collected.

## 12. Outcomes

- Measurement of soil pH levels across different locations.
- Estimation of nitrogen, phosphorus and potassium content.
- Identification of variations in soil properties between sites.
- Structured datasets of soil measurements.
- Graphs and tables for comparative analysis.
- Better understanding of local soil characteristics and their environmental significance.

## 13. Applications

- **Agricultural soil monitoring** – nutrient status of farm soil.
- **Precision agriculture** – location-based soil assessment.
- **Fertiliser management** – guidance for nutrient management.
- **Environmental monitoring** – variations in soil characteristics.
- **Educational research** – studying soil properties and sensor-based monitoring.
- **Land assessment** – comparing soil conditions across locations.

## 14. SDG Mapping

- **SDG 15 – Life on Land:** encourages soil health monitoring and sustainable management of land resources.
- **SDG 13 – Climate Action:** supports sustainable agricultural practices that can reduce environmental impact.

## 15. Conclusion

- The project provides a sensor-based approach for measuring and comparing soil pH and NPK levels across sites.
- Arduino-based data acquisition enables direct experimental collection of soil readings.
- The data is organised and visualised to identify variations in soil characteristics between locations.
- The study can give useful insight into local soil conditions and their environmental significance.
- Validation on 8,773 government lab results from 9 Bengaluru blocks confirms that soil differs between
  sites, most strongly for phosphorus and potassium, and shows that a site needs many readings, not one.

## 16. References

1. Fathima, N., Vinay Kumar, S. B., and Bagali, M. U. (2026). An Embedded IoT-Based System for Real-Time NPK Soil Quality Monitoring in Precision Agriculture. *Engineering, Technology & Applied Science Research.*
2. Kumar, L. L., Srivani, M., Nishath, M. T., Akhil, T., Naveen, A., and Charith Kumar, K. (2025). Monitoring of Soil Nutrients Using Soil NPK Sensor and Arduino. *Eco. Env. & Cons.*, 30, S239–S246.
3. Chandniha, S. K., Chouskey, H., Khunte, S. K., Sharma, M., and Harithalekshmi, V. (2026). Estimation of Soil Nitrogen, Phosphorous and Potassium Using IoT Based Sensor. *Journal of Experimental Agriculture International*, 46(8), 557–564.
4. McCole, M., Bradley, M., McCaul, M., and McCrudden, D. (2026). A Low-Cost Portable System for On-Site Detection of Soil pH and Potassium Levels Using 3D Printed Sensors. *Results in Engineering*, 20, 101564.
5. Vogel, S., Emmerich, K., Schröter, I., Bönecke, E., Schwanghart, W., Rühlmann, J., Kramer, E., and Gebbers, R. (2025). The Effect of Soil Moisture Content and Soil Texture on Fast In Situ pH Measurements with Two Types of Robust Ion-Selective Electrodes. *SOIL*, 10, 321–333.
6. Vikuk, V., Spirkaneder, A., Noack, P., and Duemig, A. (2024). Validation of a Sensor-System for Real-Time Measurement of Mineralized Nitrogen in Soils. *Smart Agricultural Technology*, 7, 100390.
