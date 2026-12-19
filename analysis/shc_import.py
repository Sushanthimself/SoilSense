"""Turn the Soil Health Card (SHC) Karnataka file into the project's readings CSV.

Source file: "Soil Health Data: District and Village wise Soil Health Information
for Karnataka" (Ministry of Agriculture and Farmers Welfare, via dataful.in).
One row per lab-tested soil sample, N / P / K in kg/ha.

Usage:
    # see which villages have the most samples
    python3 analysis/shc_import.py data/shc/raw/karnataka.csv --list

    # default: Bengaluru districts, the 6 villages with the most samples
    python3 analysis/shc_import.py data/shc/raw/karnataka.csv

    # choose yourself
    python3 analysis/shc_import.py data/shc/raw/karnataka.csv \
        --district "bengaluru,bangalore" --years 2023-24,2024-25,2025-26 \
        --villages "Hesaraghatta,Doddaballapura"

Writes:
    data/shc_readings.csv   site, sample, ph, nitrogen_mgkg, phosphorus_mgkg,
                            potassium_mgkg (+ kg/ha, year, district, lat/lon)
    dashboard/data.js       the same rows, so dashboard/index.html shows them
"""

import argparse
import csv
import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from soil_rules import MGKG_TO_KGHA  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

COL = {
    "year": "fiscal_year",
    "district": "district_as_per_lgd",
    "district_src": "district_as_per_source",
    "village": "village",
    "lat": "latitude",
    "lon": "longitude",
    "N": "nitrogen_kg_per_hectare",
    "P": "phosphorous_kg_per_hectare",
    "K": "potassium_kg_per_hectare",
    "ph": "ph",
}

# Values outside these are treated as data-entry errors and skipped.
PLAUSIBLE = {"ph": (3.0, 11.0), "N": (0, 2000), "P": (0, 500), "K": (0, 3000)}

OUT_FIELDS = ["site", "sample", "ph", "nitrogen_mgkg", "phosphorus_mgkg", "potassium_mgkg",
              "nitrogen_kgha", "phosphorus_kgha", "potassium_kgha",
              "fiscal_year", "district", "latitude", "longitude"]


def norm(s):
    return " ".join((s or "").strip().split()).title()


def read_rows(path, districts, years):
    """Yield cleaned rows for the chosen districts/years; count what was skipped."""
    skipped = Counter()
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = [c for c in COL.values() if c not in (reader.fieldnames or [])]
        if missing:
            sys.exit("This file is missing expected column(s): " + ", ".join(missing) +
                     "\nDownload the CSV version of the Karnataka SHC dataset.")
        for row in reader:
            district = row[COL["district"]] or row[COL["district_src"]]
            if districts and not any(d in district.lower() for d in districts):
                continue
            if years and row[COL["year"]].strip() not in years:
                continue
            try:
                vals = {k: float(row[COL[k]]) for k in ("ph", "N", "P", "K")}
            except ValueError:
                skipped["missing value"] += 1
                continue
            if any(not lo <= vals[k] <= hi for k, (lo, hi) in PLAUSIBLE.items()):
                skipped["implausible value"] += 1
                continue
            village = norm(row[COL["village"]])
            if not village:
                skipped["no village name"] += 1
                continue
            yield {"district": norm(district), "village": village, "year": row[COL["year"]].strip(),
                   "lat": row[COL["lat"]], "lon": row[COL["lon"]], **vals}
    read_rows.skipped = skipped


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("raw", help="SHC Karnataka CSV")
    ap.add_argument("--district", default="bengaluru,bangalore",
                    help="comma-separated parts of district names (case-insensitive); '' for all")
    ap.add_argument("--years", default="", help="comma-separated fiscal years, e.g. 2024-25,2025-26")
    ap.add_argument("--villages", default="", help="comma-separated village names (overrides --top)")
    ap.add_argument("--top", type=int, default=6, help="use the N villages with the most samples")
    ap.add_argument("--min-samples", type=int, default=15, help="ignore villages with fewer samples")
    ap.add_argument("--list", action="store_true", help="only list villages and sample counts")
    ap.add_argument("--out", default=os.path.join(ROOT, "data", "shc_readings.csv"))
    ap.add_argument("--no-dashboard", action="store_true", help="don't write dashboard/data.js")
    args = ap.parse_args()

    districts = [d.strip().lower() for d in args.district.split(",") if d.strip()]
    years = {y.strip() for y in args.years.split(",") if y.strip()}

    groups = defaultdict(list)
    for r in read_rows(args.raw, districts, years):
        groups[(r["district"], r["village"])].append(r)
    skipped = read_rows.skipped

    if not groups:
        sys.exit("No rows matched. Try --list with --district '' to see district and village names.")

    ranked = sorted(groups.items(), key=lambda kv: -len(kv[1]))
    if args.list:
        print(f"{'Samples':>8}  {'Village':<28}District / years")
        for (district, village), rows in ranked[:60]:
            yrs = ", ".join(sorted({r['year'] for r in rows}))
            print(f"{len(rows):>8}  {village:<28}{district} / {yrs}")
        if len(ranked) > 60:
            print(f"   ... {len(ranked) - 60} more villages")
        return

    if args.villages:
        wanted = [norm(v) for v in args.villages.split(",") if v.strip()]
        chosen = [(k, v) for k, v in ranked if k[1] in wanted]
        missing = set(wanted) - {k[1] for k, _ in chosen}
        if missing:
            print("Not found (check --list): " + ", ".join(sorted(missing)))
    else:
        chosen = [(k, v) for k, v in ranked if len(v) >= args.min_samples][:args.top]
    if len(chosen) < 2:
        sys.exit("Fewer than 2 villages selected; lower --min-samples or widen --district/--years.")

    # Site label = village, plus district if two chosen villages share a name.
    name_count = Counter(k[1] for k, _ in chosen)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    out_rows = []
    for (district, village), rows in chosen:
        site = village if name_count[village] == 1 else f"{village} ({district})"
        for i, r in enumerate(rows, 1):
            out_rows.append({
                "site": site, "sample": i, "ph": r["ph"],
                "nitrogen_mgkg": round(r["N"] / MGKG_TO_KGHA, 2),
                "phosphorus_mgkg": round(r["P"] / MGKG_TO_KGHA, 2),
                "potassium_mgkg": round(r["K"] / MGKG_TO_KGHA, 2),
                "nitrogen_kgha": r["N"], "phosphorus_kgha": r["P"], "potassium_kgha": r["K"],
                "fiscal_year": r["year"], "district": district,
                "latitude": r["lat"], "longitude": r["lon"],
            })

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=OUT_FIELDS)
        w.writeheader()
        w.writerows(out_rows)

    print("Selected sites:")
    for (district, village), rows in chosen:
        print(f"  {village:<28}{district:<22}{len(rows):>5} samples  "
              f"({', '.join(sorted({r['year'] for r in rows}))})")
    if skipped:
        print("Skipped rows in the chosen districts/years: " +
              ", ".join(f"{n} {why}" for why, n in skipped.items()))
    print(f"\nWrote {len(out_rows)} readings to {args.out}")

    if not args.no_dashboard:
        js_path = os.path.join(ROOT, "dashboard", "data.js")
        with open(args.out, encoding="utf-8") as f:
            text = f.read()
        with open(js_path, "w", encoding="utf-8") as f:
            f.write("// Generated by analysis/shc_import.py - Soil Health Card lab data\n")
            f.write("window.SOIL_DATA = " + json.dumps(text) + ";\n")
            f.write("window.SOIL_DATA_LABEL = " +
                    json.dumps(f"Soil Health Card lab data: {len(chosen)} villages, {len(out_rows)} samples") + ";\n")
        print(f"Wrote dashboard data to {js_path}")


if __name__ == "__main__":
    main()
