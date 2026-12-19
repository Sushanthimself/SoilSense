# SoilSense: Low-Cost Sensor Testing of Soil pH and NPK, Validated with Soil Health Card Data from Bengaluru

EVS Project, Department of Computer Science and Engineering,
BMS Institute of Technology and Management, 2026-27.

**Team:** Advaith Badam (1TD24CS015), Gunjan Sharma (1TD24CS082),
Lahari S R Gupta (1TD24CS127), Sushant Singh Kandari (1TD24CS303)<br>
**Guide:** Dr. Basavaraj GN, Associate Professor, Dept. of CSE

A low-cost, sensor-based system that measures soil **pH** and **Nitrogen,
Phosphorus and Potassium (NPK)** for soil samples from several sites, then
compares the sites using tables and graphs.

Until the sensors are available, the project uses **real laboratory results from
the Government of India Soil Health Card (SHC) scheme**: 8,773 lab-tested samples
from the 9 blocks (taluks) of Bengaluru Urban and Bengaluru Rural, for the 2025-26
and 2026-27 cycles. On that data it runs a **validation study**:
- Do sites really differ?
- Does one sample represent a site?
- How many samples does a site need?
- Is the pattern stable from year to year?

Results: `analysis/output/validation_report.md` and section 11 of `docs/report.md`.

**Project page:** open `index.html` (in the repository root) in a browser for an overview of the
project, its findings on the real data, and links to the dashboard, the report and the code.

## Screenshots

**Dashboard: Soil Health Card results by block.** Share of samples rated
High / Medium / Low for each block, switchable between nitrogen, phosphorus,
potassium, organic carbon and pH.

![Dashboard showing phosphorus ratings for the 9 Bengaluru blocks](docs/screenshots/dashboard-soil-health-card.png)

<table>
<tr>
<td width="50%"><b>pH view</b>: Yelahanka stands out as the most acidic block.<br><br>
<img src="docs/screenshots/dashboard-ph.png" alt="Dashboard pH view by block"></td>
<td width="50%"><b>Your own readings</b>: an uploaded CSV shown as rating blocks per site (here <code>data/test_readings_made_up.csv</code>).<br><br>
<img src="docs/screenshots/dashboard-your-readings.png" alt="Dashboard showing uploaded readings as potassium rating shares for five sites"></td>
</tr>
</table>

**Suggested crops for each site** of an uploaded CSV, filtered by season and water supply,
with what each soil needs.

![Crop suggestions for five sites, with reasons and fertiliser advice](docs/screenshots/dashboard-crop-suggestions.png)

**Project report** ([PDF](docs/EVS_Project_Report.pdf)): cover, methodology and system
architecture, and validation results.

![Three pages of the project report](docs/screenshots/report-pages.png)

## Project layout

```
index.html                             project landing page (overview, findings, links)
firmware/soil_tester/soil_tester.ino   Arduino Uno sketch (pH + RS485 NPK + LCD, CSV over serial)
analysis/log_serial.py                 saves the Arduino's readings to data/readings_<date>.csv
analysis/validate_counts.py            validation study on SHC block counts (the main analysis)
analysis/analyze.py                    per-site comparison of sensor readings: table, summary CSV, chart
analysis/soil_rules.py                 SHC pH classes and N/P/K ratings used everywhere
analysis/shc_import.py, validate.py    for per-sample SHC data or your own readings (see below)
analysis/output/                       generated reports, tables and charts
dashboard/index.html                   open in a browser: SHC block results, or any readings CSV
dashboard/data.js                      dashboard data, written by validate_counts.py
dashboard/crops.js                     crop table for the dashboard's crop suggestions (pH, nutrients, seasons)
data/shc/bengaluru_block_counts.csv    SHC rating counts per block, as published on the dashboard
data/shc/SOURCE.md                     where the SHC data comes from and how it was collected
data/sample_readings_illustrative.csv  the illustrative values from the Review 1 slides
data/test_readings_made_up.csv         made-up readings for trying the dashboard upload
docs/report.md                         full project write-up (source text)
docs/screenshots/                      dashboard and report screenshots used in this README
docs/EVS_Project_Report.pdf            the write-up as a formatted PDF, with figures
docs/build_pdf.py                      rebuilds the PDF from report.md and analysis/output/
```

To rebuild the PDF after changing the report or re-running the analysis:

```bash
pip install reportlab
```

```bash
python3 docs/build_pdf.py
```

## Running the validation study (no hardware needed)

```bash
pip install matplotlib
```

```bash
python3 analysis/validate_counts.py data/shc/bengaluru_block_counts.csv
```

This writes `analysis/output/validation_report.md`, `validation_tables.csv`,
`block_ratings.png`, `year_stability.png` and `dashboard/data.js`. Then open
`dashboard/index.html` in a browser. Without matplotlib everything except the charts still runs.

**Adding more sites or cycles.** On https://soilhealth.dac.gov.in/nutrient-dashboard pick a cycle,
click **Filter**, choose a state and district (or a block, for village rows), switch to **Table View**
and copy each row into `data/shc/bengaluru_block_counts.csv`. The columns are in the same order as the
table: N, P, K and OC (High, Medium, Low), then EC (non-saline, saline), then pH (alkaline, acidic,
neutral).

**If you get per-sample data** (for example the paid Karnataka file on dataful.in, or your own
readings), `analysis/shc_import.py` and `analysis/validate.py` also give site averages, spread and a
sensor-accuracy simulation. Your own readings can be compared with lab values using
`python3 analysis/validate.py data/shc_readings.csv --field data/field_readings.csv` (columns
`site,ph` and optionally `nitrogen_mgkg,phosphorus_mgkg,potassium_mgkg`).

## How it works

```
Soil sample ──► pH sensor ──┐
                            ├──► Arduino Uno ──► LCD (live readings)
Soil sample ──► NPK sensor ─┘   (RS485/Modbus)  └──► Serial ──► CSV ──► analysis ──► graphs & tables
```

1. **Site selection** – give every site an ID (e.g. `S1-Rice`).
2. **Sample collection** – collect, label and store each sample separately.
3. **Measurement** – insert the pH probe and NPK probe into the sample.
4. **Arduino processing** – the sketch averages 5 readings and shows them on the LCD.
5. **Data recording** – every reading is sent over USB as a CSV line and logged.
6. **Comparative analysis** – `analyze.py` or the dashboard compares the sites.

## Hardware

| Part | Notes |
|---|---|
| Arduino Uno | |
| Analog soil pH sensor module | signal → A0 |
| RS485 soil NPK sensor (Modbus RTU, JXCT-type) | needs 9–24 V supply; 9600 baud, address 0x01 by default |
| MAX485 RS485 module | RO → D2, DI → D3, DE + RE → D7, A/B → sensor A/B |
| 16x2 LCD with I2C backpack | SDA → A4, SCL → A5, address 0x27 (or 0x3F) |
| Jumper wires, 9–12 V power supply | connect all grounds together |

## Software setup

**Arduino:** open `firmware/soil_tester/soil_tester.ino` in the Arduino IDE,
install *LiquidCrystal I2C* (Frank de Brabander) from the Library Manager,
select *Arduino Uno* and upload. Open the Serial Monitor at 9600 baud with
line ending *Newline*.

Serial commands:

| Command | Effect |
|---|---|
| `site S2-Maize` | set the label for the next readings |
| `read` | take one averaged reading now |
| `auto on` / `auto off` | automatic reading every 5 s |
| `cal` | print the raw pH voltage, for calibration |

**pH calibration (do this before collecting data).** The slope/offset in the
sketch are starting values only. Put the probe in pH 4.00 buffer, type `cal`,
note the voltage V1; repeat in pH 6.86 (or 7.00) buffer for V2. Then set
`PH_SLOPE = (6.86 - 4.00) / (V2 - V1)` and `PH_OFFSET = 4.00 - PH_SLOPE * V1`
and upload again.

**Logging readings to a file** (close the Serial Monitor first):

```bash
pip install pyserial matplotlib
```

```bash
python3 analysis/log_serial.py
```

```bash
python3 analysis/log_serial.py --port /dev/cu.usbmodem1101
```

The first command lists ports; the second logs to `data/readings_<date>.csv`.
You can type `site ...` and `read` in the same window.

**Analysing:**

```bash
python3 analysis/analyze.py data/sample_readings_illustrative.csv
```

This prints the comparison, writes `analysis/output/site_summary.csv` (opens in
Excel) and `analysis/output/comparison_chart.png`.

**Dashboard:** open `dashboard/index.html` in a browser, then click **Upload CSV**
or drop a readings CSV on the page. The file stays on your computer: the browser reads it
and nothing is sent to a server.

- Your readings first appear **as rating blocks**: each site gets a bar showing what share of
  its readings are High / Medium / Low (pH: Acidic / Neutral / Alkaline), the same view as the
  Soil Health Card results. Each reading is rated on its own with the Soil Health Card limits.
- **Show site averages chart** switches to site averages with spread and a ± SD table.
- Your file stays loaded while you look at the other views (**Back to <your file>** returns to it)
  and after a reload: the browser keeps it in its local storage on your computer. **Remove this
  file** forgets it.
- **Suggested crops:** under the table, each site gets the 5 best crops for its average pH and
  N / P / K, from about 20 crops grown around Bengaluru, with the reason for each and what the
  soil needs (nitrogen, phosphate, potash, lime or gypsum). Pick the **season** (Kharif / Rabi /
  Summer) and **irrigated or rain-fed** to filter the list. Crop pH ranges, seasons and
  nutrient needs are in `dashboard/crops.js` with their sources; edit that file to add crops.
  Suggestions are indicative, so check with the local Raitha Samparka Kendra or KVK.
- Required columns: `site, ph, nitrogen_mgkg, phosphorus_mgkg, potassium_mgkg` (any order;
  extra columns are ignored, incomplete rows are skipped and counted).
- To try it, load `data/test_readings_made_up.csv` (30 made-up readings from 5 sites).
  After editing a file you can pick the same file again to reload it.

## Interpreting results

* **pH** uses the Soil Health Card classes (6.5–7.5 normal, etc.).
* **N, P, K** are rated Low / Medium / High with the Soil Health Card limits
  (N 280–560, P 10–25, K 120–280 kg/ha). Sensor values in mg/kg are converted × 2.24.
* Low-cost probes give indicative values; for a fair comparison keep moisture,
  depth and probe placement the same at every site, and take several readings per site.

## Data note

`data/sample_readings_illustrative.csv` holds the **illustrative** values shown on
the Review 1 slides, not field measurements. Replace it with logged readings
once samples are collected.
