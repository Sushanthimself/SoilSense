"""Validation study on Soil Health Card lab data.

Usage:
    python3 analysis/validate.py data/shc_readings.csv
    python3 analysis/validate.py data/shc_readings.csv --field data/field_readings.csv

Answers four questions with real lab data (no hardware needed):
  1. Do the sites really differ?   one-way ANOVA per parameter, p-value by
                                   permutation test, plus effect size (eta squared)
  2. Does one sample represent a site?  share of samples whose rating matches
                                   the site's majority rating
  3. How many samples does a site need?  bootstrap: smallest n whose mean lands
                                   within +/-0.2 pH or +/-10 % of the site mean
                                   in 95 % of resamples
  4. How accurate must a low-cost sensor be?  add simulated sensor error to the
                                   lab values and count how many ratings change
Optional: --field compares your own readings (pH pen / kit / sensor) with the
lab range for the same site.

Writes to analysis/output/: validation_report.md, validation_tables.csv,
site_boxplots.png and sensor_error.png (charts need matplotlib).
Standard library only; results are reproducible (fixed random seed).
"""

import argparse
import csv
import math
import os
import random
import statistics
import sys
from collections import Counter, OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from soil_rules import MGKG_TO_KGHA, NPK_LIMITS, PH_CLASSES, ph_class, rating_kgha  # noqa: E402

PARAMS = OrderedDict([
    ("ph", "pH"),
    ("N", "Nitrogen (kg/ha)"),
    ("P", "Phosphorus (kg/ha)"),
    ("K", "Potassium (kg/ha)"),
])
NPK_ERRORS = [0.05, 0.10, 0.20, 0.30]   # relative sensor error (SD)
PH_ERRORS = [0.1, 0.2, 0.3, 0.5]        # absolute pH sensor error (SD)
SHORT = {"ph": "pH", "N": "nitrogen", "P": "phosphorus", "K": "potassium"}
SIZE_STEPS = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 80, 100, 150, 200]


# ---------------------------------------------------------------- loading
def load(path):
    """Return {site: [ {ph, N, P, K} in kg/ha ]} from a project readings CSV."""
    sites = OrderedDict()
    skipped = 0
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(line for line in f if not line.startswith("#")):
            try:
                rec = {"ph": float(row["ph"])}
                for key, name in (("N", "nitrogen"), ("P", "phosphorus"), ("K", "potassium")):
                    kgha = row.get(f"{name}_kgha")
                    rec[key] = float(kgha) if kgha not in (None, "") else float(row[f"{name}_mgkg"]) * MGKG_TO_KGHA
            except (KeyError, TypeError, ValueError):
                skipped += 1
                continue
            sites.setdefault(row["site"].strip(), []).append(rec)
    return sites, skipped


def rating(param, value):
    return ph_class(value) if param == "ph" else rating_kgha(param, value)


# ---------------------------------------------------------------- 1. site differences
def f_statistic(groups):
    allv = [v for g in groups for v in g]
    grand = sum(allv) / len(allv)
    ssb = sum(len(g) * (sum(g) / len(g) - grand) ** 2 for g in groups)
    ssw = sum((v - sum(g) / len(g)) ** 2 for g in groups for v in g)
    k, n = len(groups), len(allv)
    if ssw == 0:
        return math.inf, 1.0
    return (ssb / (k - 1)) / (ssw / (n - k)), ssb / (ssb + ssw)


def permutation_p(groups, f_obs, rng, n_perm):
    pooled = [v for g in groups for v in g]
    sizes = [len(g) for g in groups]
    hits = 0
    for _ in range(n_perm):
        rng.shuffle(pooled)
        start, shuffled = 0, []
        for s in sizes:
            shuffled.append(pooled[start:start + s])
            start += s
        if f_statistic(shuffled)[0] >= f_obs:
            hits += 1
    return (hits + 1) / (n_perm + 1)


def site_differences(sites, rng, n_perm):
    out = []
    for p in PARAMS:
        groups = [[r[p] for r in rs] for rs in sites.values()]
        f, eta2 = f_statistic(groups)
        out.append({"param": p, "F": f, "eta2": eta2, "p": permutation_p(groups, f, rng, n_perm)})
    return out


def site_stats(sites):
    out = []
    for site, rs in sites.items():
        for p in PARAMS:
            vals = [r[p] for r in rs]
            mean = statistics.mean(vals)
            sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
            half = 1.96 * sd / math.sqrt(len(vals))
            qs = statistics.quantiles(vals, n=20) if len(vals) >= 2 else [vals[0]] * 19
            out.append({"site": site, "param": p, "n": len(vals), "mean": mean, "sd": sd,
                        "ci_low": mean - half, "ci_high": mean + half,
                        "p05": qs[0], "median": statistics.median(vals), "p95": qs[-1],
                        "rating": rating(p, mean)})
    return out


# ---------------------------------------------------------------- 2. one sample vs site
def single_sample_agreement(sites):
    out = []
    for site, rs in sites.items():
        for p in PARAMS:
            ratings = [rating(p, r[p]) for r in rs]
            majority, count = Counter(ratings).most_common(1)[0]
            out.append({"site": site, "param": p, "majority": majority,
                        "agree": count / len(ratings)})
    return out


# ---------------------------------------------------------------- 3. samples needed
def samples_needed(sites, rng, n_boot):
    out = []
    for site, rs in sites.items():
        for p in PARAMS:
            vals = [r[p] for r in rs]
            mean = statistics.mean(vals)
            tol = 0.2 if p == "ph" else 0.10 * abs(mean)
            needed = None
            for n in SIZE_STEPS:
                if n > len(vals):
                    break
                within = sum(abs(statistics.fmean(rng.choices(vals, k=n)) - mean) <= tol
                             for _ in range(n_boot))
                if within / n_boot >= 0.95:
                    needed = n
                    break
            out.append({"site": site, "param": p, "tolerance": tol, "available": len(vals),
                        "needed": needed})
    return out


# ---------------------------------------------------------------- 4. sensor error
def sensor_error(sites, rng, reps):
    allrecs = [r for rs in sites.values() for r in rs]
    out = []
    for p in PARAMS:
        levels = PH_ERRORS if p == "ph" else NPK_ERRORS
        for err in levels:
            same = total = 0
            for _ in range(reps):
                for r in allrecs:
                    true = r[p]
                    noisy = true + rng.gauss(0, err) if p == "ph" else true * (1 + rng.gauss(0, err))
                    same += rating(p, true) == rating(p, noisy)
                    total += 1
            out.append({"param": p, "error": err, "unchanged": same / total})
    return out


# ---------------------------------------------------------------- optional field check
def field_check(path, sites, stats):
    lookup = {(s["site"], s["param"]): s for s in stats}
    out = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            site = row.get("site", "").strip()
            for p, col, factor in (("ph", "ph", 1), ("N", "nitrogen_mgkg", MGKG_TO_KGHA),
                                   ("P", "phosphorus_mgkg", MGKG_TO_KGHA),
                                   ("K", "potassium_mgkg", MGKG_TO_KGHA)):
                if not row.get(col, "").strip():
                    continue
                ref = lookup.get((site, p))
                if not ref:
                    out.append({"site": site, "param": p, "value": float(row[col]) * factor,
                                "note": "site not in lab data"})
                    continue
                v = float(row[col]) * factor
                out.append({"site": site, "param": p, "value": v, "lab_mean": ref["mean"],
                            "diff": v - ref["mean"], "inside": ref["p05"] <= v <= ref["p95"],
                            "rating_match": rating(p, v) == ref["rating"], "note": ""})
    return out


# ---------------------------------------------------------------- output
def fmt(p, v):
    return f"{v:.2f}" if p == "ph" else f"{v:.0f}"


def p_text(pv, n_perm):
    return f"< {1 / (n_perm + 1):.4f}" if pv <= 1 / (n_perm + 1) else f"{pv:.4f}"


def write_report(path, src, sites, skipped, diffs, stats, agree, needed, errs, field, n_perm):
    total = sum(len(v) for v in sites.values())
    L = []
    L.append("# Validation study – Soil Health Card lab data\n")
    L.append(f"Data: `{os.path.basename(src)}` – {len(sites)} sites, {total} lab-tested samples"
             + (f" ({skipped} incomplete rows skipped)" if skipped else "") + ".\n")
    L.append("Ratings use the Soil Health Card thresholds (see `analysis/soil_rules.py`).\n")

    L.append("## Site averages\n")
    L.append("| Site | n | pH | N (kg/ha) | P (kg/ha) | K (kg/ha) |")
    L.append("|---|---|---|---|---|---|")
    by = {(s["site"], s["param"]): s for s in stats}
    for site, rs in sites.items():
        cells = []
        for p in PARAMS:
            s = by[(site, p)]
            cells.append(f"{fmt(p, s['mean'])} ± {fmt(p, s['ci_high'] - s['mean'])} ({s['rating']})")
        L.append(f"| {site} | {len(rs)} | " + " | ".join(cells) + " |")
    L.append("\n± is the 95 % confidence interval of the mean; the rating in brackets is for the mean.\n")

    L.append("## 1. Do the sites really differ?\n")
    L.append("One-way ANOVA across sites; p-value from a permutation test "
             f"({n_perm} shuffles). Eta squared = share of the variation explained by the site.\n")
    L.append("| Parameter | F | p-value | Eta squared | Result |")
    L.append("|---|---|---|---|---|")
    for d in diffs:
        verdict = ("sites differ" if d["p"] < 0.05 else "no clear difference")
        L.append(f"| {PARAMS[d['param']]} | {d['F']:.2f} | {p_text(d['p'], n_perm)} | "
                 f"{d['eta2'] * 100:.0f} % | {verdict} |")
    sig = [SHORT[d["param"]] for d in diffs if d["p"] < 0.05]
    strongest = max(diffs, key=lambda d: d["eta2"])
    L.append("")
    if sig:
        L.append(f"**Finding:** {', '.join(sig)} differ significantly between sites (p < 0.05). "
                 f"The site explains the most variation for {SHORT[strongest['param']]} "
                 f"({strongest['eta2'] * 100:.0f} %). "
                 "The rest of the variation is within sites, so one reading per site is not enough.\n")
    else:
        L.append("**Finding:** no parameter differs significantly between these sites; "
                 "most variation is within sites.\n")

    L.append("## 2. Does one sample represent its site?\n")
    L.append("Share of individual samples whose rating matches the site's most common rating.\n")
    L.append("| Site | " + " | ".join(PARAMS.values()) + " |")
    L.append("|---|" + "---|" * len(PARAMS))
    ag = {(a["site"], a["param"]): a for a in agree}
    for site in sites:
        L.append(f"| {site} | " + " | ".join(
            f"{ag[(site, p)]['agree'] * 100:.0f} % ({ag[(site, p)]['majority']})" for p in PARAMS) + " |")
    worst = min(agree, key=lambda a: a["agree"])
    L.append(f"\n**Finding:** at worst ({worst['site']}, {SHORT[worst['param']]}) only "
             f"{worst['agree'] * 100:.0f} % of single samples give the site's usual rating.\n")

    L.append("## 3. How many samples does a site need?\n")
    L.append("Smallest number of samples whose average lands within ±0.2 pH, or within ±10 % "
             "of the site mean for N/P/K, in 95 % of bootstrap resamples.\n")
    L.append("| Site | " + " | ".join(PARAMS.values()) + " |")
    L.append("|---|" + "---|" * len(PARAMS))
    nd = {(x["site"], x["param"]): x for x in needed}
    for site in sites:
        cells = []
        for p in PARAMS:
            x = nd[(site, p)]
            cells.append(str(x["needed"]) if x["needed"] else f"> {x['available']}")
        L.append(f"| {site} | " + " | ".join(cells) + " |")
    L.append("\n\"> n\" means even all n samples the site has were not enough.\n")
    for p in PARAMS:
        xs = [x for x in needed if x["param"] == p]
        found = [x["needed"] for x in xs if x["needed"]]
        short = sum(1 for x in xs if not x["needed"])
        line = f"- **{SHORT[p]}:** "
        line += ((f"{min(found)}–{max(found)}" if min(found) != max(found) else f"{found[0]}") + " samples per site"
                 if found else "not reached at any site")
        if short:
            line += f"; {short} site(s) need more samples than the lab data has"
        L.append(line)
    L.append("\n**Finding:** a single reading cannot characterise a site. The field protocol should "
             "take many readings per site (see the numbers above) and average them; the most "
             "variable parameter decides how many.\n")

    L.append("## 4. How accurate must a low-cost sensor be?\n")
    L.append("Random error added to every lab value (normal, SD shown); share of ratings that "
             "stay the same.\n")
    L.append("| Parameter | Sensor error (SD) | Ratings unchanged |")
    L.append("|---|---|---|")
    for e in errs:
        lvl = f"±{e['error']:.1f} pH" if e["param"] == "ph" else f"±{e['error'] * 100:.0f} %"
        L.append(f"| {PARAMS[e['param']]} | {lvl} | {e['unchanged'] * 100:.1f} % |")
    npk10 = [e for e in errs if e["param"] != "ph" and abs(e["error"] - 0.10) < 1e-9]
    npk30 = [e for e in errs if e["param"] != "ph" and abs(e["error"] - 0.30) < 1e-9]
    if npk10 and npk30:
        L.append(f"\n**Finding:** with ±10 % error, {min(e['unchanged'] for e in npk10) * 100:.0f}–"
                 f"{max(e['unchanged'] for e in npk10) * 100:.0f} % of N/P/K ratings stay correct; "
                 f"with ±30 % this falls to {min(e['unchanged'] for e in npk30) * 100:.0f}–"
                 f"{max(e['unchanged'] for e in npk30) * 100:.0f} %. Calibrating the sensor matters "
                 "most for samples close to a rating boundary.\n")

    if field is not None:
        L.append("## 5. Field readings compared with the lab range\n")
        L.append("| Site | Parameter | Your value | Lab mean | Difference | Inside lab 5–95 % range | Same rating |")
        L.append("|---|---|---|---|---|---|---|")
        for x in field:
            if x["note"]:
                L.append(f"| {x['site']} | {PARAMS[x['param']]} | {fmt(x['param'], x['value'])} | – | – | {x['note']} | – |")
            else:
                L.append(f"| {x['site']} | {PARAMS[x['param']]} | {fmt(x['param'], x['value'])} | "
                         f"{fmt(x['param'], x['lab_mean'])} | {x['diff']:+.2f} | "
                         f"{'yes' if x['inside'] else 'no'} | {'yes' if x['rating_match'] else 'no'} |")
        L.append("")

    L.append("## Limitations\n")
    L.append("- Lab samples come from farmers' fields across several survey years, not one sampling day.")
    L.append("- A village is treated as one site; fields within a village can differ a lot (see section 2).")
    L.append("- The sensor-error test is a simulation; real probe errors may be biased, not only random.")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def write_tables(path, diffs, stats, agree, needed, errs, field):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "site", "parameter", "metric", "value"])
        for d in diffs:
            for m in ("F", "eta2", "p"):
                w.writerow(["site_differences", "", d["param"], m, round(d[m], 6)])
        for s in stats:
            for m in ("n", "mean", "sd", "ci_low", "ci_high", "p05", "median", "p95", "rating"):
                w.writerow(["site_stats", s["site"], s["param"], m,
                            round(s[m], 4) if isinstance(s[m], float) else s[m]])
        for a in agree:
            w.writerow(["single_sample_agreement", a["site"], a["param"], "agree", round(a["agree"], 4)])
            w.writerow(["single_sample_agreement", a["site"], a["param"], "majority", a["majority"]])
        for x in needed:
            w.writerow(["samples_needed", x["site"], x["param"], "needed",
                        x["needed"] if x["needed"] else f">{x['available']}"])
        for e in errs:
            w.writerow(["sensor_error", "", e["param"], f"unchanged_at_{e['error']}", round(e["unchanged"], 4)])
        for x in field or []:
            w.writerow(["field_check", x["site"], x["param"], "value", round(x["value"], 3)])


def draw_charts(out_dir, sites, errs):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return []
    paths = []

    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    names = list(sites)
    for ax, p in zip(axes.flat, PARAMS):
        data = [[r[p] for r in sites[s]] for s in names]
        ax.boxplot(data, showfliers=False, patch_artist=True,
                   boxprops={"facecolor": "#adc9e6", "edgecolor": "#1b3d6d"},
                   medianprops={"color": "#1b3d6d", "linewidth": 2})
        ax.set_xticks(range(1, len(names) + 1))
        ax.set_xticklabels(names, rotation=20, ha="right", fontsize=9)
        ax.set_title(PARAMS[p], fontweight="bold", color="#1b3d6d")
        ax.grid(axis="y", linestyle="--", alpha=0.5)
        limits = NPK_LIMITS[p] if p in NPK_LIMITS else [u for u, _ in PH_CLASSES[:-1]]
        lo, hi = min(min(d) for d in data), max(max(d) for d in data)
        for lim in limits:
            if lo <= lim <= hi:
                ax.axhline(lim, color="#b4432f", linestyle=":", linewidth=1)
    fig.suptitle("Spread of lab values within each site (boxes: middle 50 %, whiskers: typical range; "
                 "red dotted: rating class limits)", fontsize=10)
    fig.tight_layout()
    path = os.path.join(out_dir, "site_boxplots.png")
    fig.savefig(path, dpi=140)
    plt.close(fig)
    paths.append(path)

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.2))
    colours = {"N": "#1b3d6d", "P": "#5b8ec4", "K": "#7fa9d6"}
    for p in ("N", "P", "K"):
        pts = [e for e in errs if e["param"] == p]
        a1.plot([e["error"] * 100 for e in pts], [e["unchanged"] * 100 for e in pts],
                marker="o", color=colours[p], label=PARAMS[p].split(" ")[0], linewidth=2)
    a1.set_xlabel("Sensor error, SD (%)")
    a1.set_ylabel("Ratings unchanged (%)")
    a1.set_title("N / P / K", fontweight="bold", color="#1b3d6d")
    a1.legend(frameon=False)
    pts = [e for e in errs if e["param"] == "ph"]
    a2.plot([e["error"] for e in pts], [e["unchanged"] * 100 for e in pts],
            marker="o", color="#17212e", linewidth=2)
    a2.set_xlabel("Sensor error, SD (pH units)")
    a2.set_title("pH class", fontweight="bold", color="#1b3d6d")
    for ax in (a1, a2):
        ax.set_ylim(0, 100)
        ax.grid(linestyle="--", alpha=0.5)
    fig.suptitle("How sensor error changes soil ratings (simulated on lab data)", fontsize=11)
    fig.tight_layout()
    path = os.path.join(out_dir, "sensor_error.png")
    fig.savefig(path, dpi=140)
    plt.close(fig)
    paths.append(path)
    return paths


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", help="readings CSV, e.g. data/shc_readings.csv")
    ap.add_argument("--field", help="your own readings: site, ph[, nitrogen_mgkg, phosphorus_mgkg, potassium_mgkg]")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "output"))
    ap.add_argument("--permutations", type=int, default=2000)
    ap.add_argument("--bootstrap", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    sites, skipped = load(args.csv)
    sites = OrderedDict((k, v) for k, v in sites.items() if len(v) >= 2)
    if len(sites) < 2:
        sys.exit("Need at least 2 sites with 2 or more samples each.")

    rng = random.Random(args.seed)
    print("1/4 testing site differences ...")
    diffs = site_differences(sites, rng, args.permutations)
    stats = site_stats(sites)
    agree = single_sample_agreement(sites)
    print("2/4 bootstrapping sample sizes ...")
    needed = samples_needed(sites, rng, args.bootstrap)
    print("3/4 simulating sensor error ...")
    errs = sensor_error(sites, rng, reps=20)
    field = field_check(args.field, sites, stats) if args.field else None

    print("4/4 writing results ...")
    os.makedirs(args.out, exist_ok=True)
    report = os.path.join(args.out, "validation_report.md")
    write_report(report, args.csv, sites, skipped, diffs, stats, agree, needed, errs, field, args.permutations)
    tables = os.path.join(args.out, "validation_tables.csv")
    write_tables(tables, diffs, stats, agree, needed, errs, field)
    charts = draw_charts(args.out, sites, errs)

    print()
    for d in diffs:
        print(f"  {PARAMS[d['param']]:<20} F={d['F']:8.2f}  p={p_text(d['p'], args.permutations):>9}  "
              f"site explains {d['eta2'] * 100:4.0f} %")
    print(f"\nReport : {report}\nTables : {tables}")
    print("Charts : " + (", ".join(charts) if charts else "skipped (pip install matplotlib)"))


if __name__ == "__main__":
    main()
