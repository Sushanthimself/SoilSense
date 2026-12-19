"""Compare soil pH and NPK readings across sites.

Usage:
    python analysis/analyze.py data/sample_readings_illustrative.csv
    python analysis/analyze.py data/readings_2026-12-20.csv --out analysis/output

Reads any CSV with the columns
    site, ph, nitrogen_mgkg, phosphorus_mgkg, potassium_mgkg
(extra columns such as timestamp or sample are ignored), then:
  * prints a per-site comparison table,
  * writes site_summary.csv (opens in Excel),
  * draws comparison_chart.png if matplotlib is installed.
"""

import argparse
import csv
import os
import statistics
import sys
from collections import OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from soil_rules import assessment, nutrient_rating, ph_class  # noqa: E402

FIELDS = {
    "ph": "ph",
    "N": "nitrogen_mgkg",
    "P": "phosphorus_mgkg",
    "K": "potassium_mgkg",
}


def load(path):
    sites = OrderedDict()
    skipped = 0
    with open(path, newline="", encoding="utf-8") as f:
        rows = (line for line in f if not line.startswith("#"))
        for row in csv.DictReader(rows):
            try:
                values = {key: float(row[col]) for key, col in FIELDS.items()}
            except (KeyError, TypeError, ValueError):
                skipped += 1  # e.g. NPK sensor did not answer
                continue
            sites.setdefault(row["site"].strip(), []).append(values)
    return sites, skipped


def summarise(sites):
    summary = []
    for site, readings in sites.items():
        mean = {k: statistics.mean(r[k] for r in readings) for k in FIELDS}
        spread = {k: (statistics.stdev(r[k] for r in readings) if len(readings) > 1 else 0.0)
                  for k in FIELDS}
        summary.append({
            "site": site,
            "readings": len(readings),
            **{f"{k}_mean": round(v, 2) for k, v in mean.items()},
            **{f"{k}_sd": round(v, 2) for k, v in spread.items()},
            "ph_class": ph_class(mean["ph"]),
            "N_rating": nutrient_rating("N", mean["N"]),
            "P_rating": nutrient_rating("P", mean["P"]),
            "K_rating": nutrient_rating("K", mean["K"]),
            "assessment": assessment(mean["ph"], mean["N"], mean["P"], mean["K"]),
        })
    return summary


def print_table(summary):
    w = max(12, max(len(s["site"]) for s in summary) + 2)
    head = f"{'Site':<{w}}{'n':>4}{'pH':>7}  {'Class':<20}{'N':>7}{'P':>7}{'K':>7}  Ratings (N/P/K)"
    print(head)
    print("-" * len(head))
    for s in summary:
        print(f"{s['site']:<{w}}{s['readings']:>4}{s['ph_mean']:>7.2f}  {s['ph_class']:<20}"
              f"{s['N_mean']:>7.1f}{s['P_mean']:>7.1f}{s['K_mean']:>7.1f}  "
              f"{s['N_rating']}/{s['P_rating']}/{s['K_rating']}")
    print()
    for s in summary:
        print(f"  {s['site']}: {s['assessment']}")
    if len(summary) > 1:
        print()
        for key, label in (("ph", "pH"), ("N", "Nitrogen"), ("P", "Phosphorus"), ("K", "Potassium")):
            hi = max(summary, key=lambda s: s[f"{key}_mean"])
            lo = min(summary, key=lambda s: s[f"{key}_mean"])
            print(f"  {label:<10} highest at {hi['site']} ({hi[key + '_mean']}), "
                  f"lowest at {lo['site']} ({lo[key + '_mean']})")


def write_csv(summary, out_dir):
    path = os.path.join(out_dir, "site_summary.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        writer.writeheader()
        writer.writerows(summary)
    return path


def draw_chart(summary, out_dir):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return None

    sites = [s["site"] for s in summary]
    x = range(len(sites))
    w = 0.26
    colours = ("#1b3d6d", "#5b8ec4", "#adc9e6")

    fig, ax = plt.subplots(figsize=(10, 5.5))
    for i, (key, label) in enumerate((("N", "Nitrogen (N)"), ("P", "Phosphorus (P)"), ("K", "Potassium (K)"))):
        ax.bar([xi + (i - 1) * w for xi in x], [s[f"{key}_mean"] for s in summary], w,
               label=label, color=colours[i], edgecolor="#1b3d6d", linewidth=0.6)
    top = max(s[f"{k}_mean"] for s in summary for k in ("N", "P", "K"))
    ax.set_ylim(0, top * 1.25)  # headroom for the legend
    ax.set_ylabel("NPK concentration (mg/kg)")
    ax.set_xlabel("Sample site")
    ax.set_xticks(list(x))
    ax.set_xticklabels(sites)
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    ax.set_axisbelow(True)

    ax2 = ax.twinx()
    ph = [s["ph_mean"] for s in summary]
    ax2.plot(list(x), ph, color="black", marker="o", linewidth=2, label="Soil pH")
    for xi, v in zip(x, ph):
        ax2.annotate(f"{v:.1f}", (xi, v), textcoords="offset points", xytext=(0, 8),
                     ha="center", fontweight="bold")
    ax2.set_ylabel("Soil pH")
    ax2.set_ylim(min(5.5, min(ph) - 0.3), max(7.5, max(ph) + 0.3))

    lines = ax.get_legend_handles_labels()
    lines2 = ax2.get_legend_handles_labels()
    ax.legend(lines[0] + lines2[0], lines[1] + lines2[1], loc="upper left", ncol=4, frameon=False)
    ax.set_title("Soil pH and NPK Levels Across Sites", fontweight="bold", color="#1b3d6d")
    fig.tight_layout()

    path = os.path.join(out_dir, "comparison_chart.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv", help="readings CSV")
    parser.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "output"),
                        help="folder for summary CSV and chart")
    args = parser.parse_args()

    sites, skipped = load(args.csv)
    if not sites:
        sys.exit("No usable readings found. Check the column names in the CSV.")

    os.makedirs(args.out, exist_ok=True)
    summary = summarise(sites)
    print_table(summary)
    if skipped:
        print(f"\n  ({skipped} incomplete row(s) skipped)")

    print(f"\nSummary table : {write_csv(summary, args.out)}")
    chart = draw_chart(summary, args.out)
    print(f"Chart         : {chart}" if chart else
          "Chart         : skipped (pip install matplotlib to draw it)")


if __name__ == "__main__":
    main()
