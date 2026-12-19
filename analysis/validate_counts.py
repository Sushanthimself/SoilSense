"""Validation study on Soil Health Card rating counts (free official dashboard data).

The official SHC nutrient dashboard (soilhealth.dac.gov.in/nutrient-dashboard) gives,
for each block (taluk), how many lab-tested samples were rated Low / Medium / High
(pH: Acidic / Neutral / Alkaline). It does not publish the measured values, so this
script works on those counts.

Usage:
    python3 analysis/validate_counts.py data/shc/bengaluru_block_counts.csv

Answers:
  1. Do the sites really differ?        chi-square test (site x rating) per parameter,
                                         effect size Cramer's V
  2. Does one sample represent a site?   share of samples with the site's most common rating
  3. How many samples does a site need?  simulation: smallest n whose most common rating
                                         matches the site's in 95 % of random draws
  4. Is the pattern stable over years?   compares two survey cycles block by block

Writes analysis/output/validation_report.md, validation_tables.csv,
block_ratings.png, year_stability.png (charts need matplotlib) and
dashboard/data.js (latest cycle, for dashboard/index.html).
Standard library only; fixed random seed.
"""

import argparse
import csv
import json
import math
import os
import random
import statistics
import sys
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# parameter -> (label, categories in display order, "worst" category for trend checks)
PARAMS = OrderedDict([
    ("n", ("Nitrogen", ["high", "medium", "low"], "low")),
    ("p", ("Phosphorus", ["high", "medium", "low"], "low")),
    ("k", ("Potassium", ["high", "medium", "low"], "low")),
    ("oc", ("Organic carbon", ["high", "medium", "low"], "low")),
    ("ph", ("pH", ["acidic", "neutral", "alkaline"], "acidic")),
])
SIZE_STEPS = [1, 3, 5, 7, 10, 15, 20, 30, 40, 50, 75, 100, 150, 200]


# ---------------------------------------------------------------- loading
def load(path):
    """{cycle: OrderedDict{block: {"district": .., param: {cat: count}}}}"""
    data = OrderedDict()
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rec = {"district": row["district"]}
            for p, (_, cats, _) in PARAMS.items():
                rec[p] = {c: int(row[f"{p}_{c}"]) for c in cats}
            data.setdefault(row["cycle"], OrderedDict())[row["block"]] = rec
    return data


# ---------------------------------------------------------------- statistics helpers
def gammq(a, x):
    """Regularized upper incomplete gamma Q(a, x) (Numerical Recipes)."""
    if x <= 0:
        return 1.0
    gln = math.lgamma(a)
    if x < a + 1:                       # series
        ap, s = a, 1.0 / a
        d = s
        for _ in range(1000):
            ap += 1
            d *= x / ap
            s += d
            if abs(d) < abs(s) * 1e-15:
                break
        return 1.0 - s * math.exp(-x + a * math.log(x) - gln)
    b = x + 1 - a                       # continued fraction
    c, d = 1e300, 1.0 / b
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-15:
            break
    return math.exp(-x + a * math.log(x) - gln) * h


def chi_square(table):
    """table: list of rows (sites) of category counts. Returns chi2, df, p, Cramer's V."""
    cols = [j for j in range(len(table[0])) if sum(r[j] for r in table) > 0]
    rows = [[r[j] for j in cols] for r in table if sum(r[j] for j in cols) > 0]
    n = sum(map(sum, rows))
    rt = [sum(r) for r in rows]
    ct = [sum(r[j] for r in rows) for j in range(len(cols))]
    chi2 = sum((rows[i][j] - rt[i] * ct[j] / n) ** 2 / (rt[i] * ct[j] / n)
               for i in range(len(rows)) for j in range(len(cols)))
    df = (len(rows) - 1) * (len(cols) - 1)
    p = gammq(df / 2, chi2 / 2) if df > 0 else 1.0
    k = min(len(rows), len(cols)) - 1
    v = math.sqrt(chi2 / (n * k)) if k > 0 else 0.0
    return chi2, df, p, v


def pname(p):
    """Parameter name for use inside a sentence."""
    return "pH" if p == "ph" else PARAMS[p][0].lower()


def strength(v):
    return "negligible" if v < 0.1 else "weak" if v < 0.2 else "moderate" if v < 0.3 else "strong"


def majority(counts):
    cat = max(counts, key=counts.get)
    total = sum(counts.values())
    return cat, counts[cat] / total if total else 0.0


def pearson(xs, ys):
    if len(xs) < 3 or statistics.pstdev(xs) == 0 or statistics.pstdev(ys) == 0:
        return float("nan")
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return cov / math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))


# ---------------------------------------------------------------- analyses
def site_differences(blocks):
    out = []
    for p, (label, cats, _) in PARAMS.items():
        table = [[b[p][c] for c in cats] for b in blocks.values()]
        chi2, df, pv, v = chi_square(table)
        out.append({"param": p, "chi2": chi2, "df": df, "p": pv, "v": v})
    return out


def samples_needed(blocks, rng, sims):
    out = []
    for name, b in blocks.items():
        for p, (_, cats, _) in PARAMS.items():
            counts = b[p]
            true_cat, share = majority(counts)
            weights = [counts[c] for c in cats]
            needed = None
            for n in SIZE_STEPS:
                hits = 0
                for _ in range(sims):
                    draw = rng.choices(cats, weights=weights, k=n)
                    tally = {c: draw.count(c) for c in cats}
                    top = max(tally.values())
                    if tally[true_cat] == top and list(tally.values()).count(top) == 1:
                        hits += 1
                if hits / sims >= 0.95:
                    needed = n
                    break
            out.append({"block": name, "param": p, "majority": true_cat, "share": share,
                        "needed": needed})
    return out


def year_stability(data):
    cycles = list(data)
    if len(cycles) < 2:
        return None, None
    new, old = cycles[0], cycles[1]
    common = [b for b in data[new] if b in data[old]]
    out = []
    for p, (label, cats, worst) in PARAMS.items():
        same = sum(majority(data[new][b][p])[0] == majority(data[old][b][p])[0] for b in common)
        share = lambda cyc, b: data[cyc][b][p][worst] / sum(data[cyc][b][p].values())
        xs = [share(old, b) for b in common]
        ys = [share(new, b) for b in common]
        worse = sum(y > x for x, y in zip(xs, ys))
        out.append({"param": p, "same_majority": same, "blocks": len(common), "worse": worse,
                    "r": pearson(xs, ys), "worst": worst,
                    "points": [(b, x, y) for b, x, y in zip(common, xs, ys)]})
    return (old, new), out


# ---------------------------------------------------------------- output
def pct(x):
    return f"{x * 100:.0f} %"


def write_report(path, src, data, latest, diffs, diffs_old, needed, cyc_pair, stab):
    blocks = data[latest]
    total = sum(sum(b["n"].values()) for b in blocks.values())
    all_total = sum(sum(b["n"].values()) for c in data.values() for b in c.values())
    L = ["# Validation study – Soil Health Card lab data (block-level rating counts)\n"]
    L.append(f"Data: `{os.path.basename(src)}`, from the official Soil Health Card nutrient dashboard. "
             f"{len(blocks)} blocks (taluks) of Bengaluru Urban and Bengaluru Rural; "
             f"{total:,} lab-tested samples in cycle {latest} ({all_total:,} over "
             f"{len(data)} cycles). The dashboard reports how many samples fall in each rating, "
             "not the measured values.\n")

    L.append(f"## Ratings by block, cycle {latest}\n")
    L.append("Share of samples in each rating (Low / Medium / High; pH: Acidic / Neutral / Alkaline).\n")
    head = "| Block | District | Samples | " + " | ".join(PARAMS[p][0] for p in PARAMS) + " |"
    L += [head, "|---|---|---|" + "---|" * len(PARAMS)]
    for name, b in blocks.items():
        cells = []
        for p, (_, cats, _) in PARAMS.items():
            tot = sum(b[p].values())
            short = {"high": "H", "medium": "M", "low": "L", "acidic": "Ac", "neutral": "N", "alkaline": "Al"}
            cells.append(" / ".join(f"{short[c]} {b[p][c] / tot * 100:.0f}" for c in cats))
        L.append(f"| {name} | {b['district']} | {sum(b['n'].values())} | " + " | ".join(cells) + " |")
    L.append("")

    L.append("## 1. Do the sites really differ?\n")
    L.append("Chi-square test of independence (block × rating). Cramér's V measures how strongly "
             "the rating depends on the block (below 0.1 negligible, 0.1–0.2 weak, 0.2–0.3 moderate, "
             "above 0.3 strong).\n")
    L.append("| Parameter | Chi-square | df | p-value | Cramér's V | Strength |" +
             (" Cramér's V previous cycle |" if diffs_old else ""))
    L.append("|---|---|---|---|---|---|" + ("---|" if diffs_old else ""))
    old_v = {d["param"]: d["v"] for d in diffs_old or []}
    for d in diffs:
        pv = "< 0.0001" if d["p"] < 1e-4 else f"{d['p']:.4f}"
        L.append(f"| {PARAMS[d['param']][0]} | {d['chi2']:.1f} | {d['df']} | {pv} | {d['v']:.2f} | "
                 f"{strength(d['v'])} |" + (f" {old_v.get(d['param'], float('nan')):.2f} |" if diffs_old else ""))
    sig = [d for d in diffs if d["p"] < 0.05]
    strong = sorted(diffs, key=lambda d: -d["v"])
    L.append("")
    L.append(f"**Finding:** {len(sig)} of {len(diffs)} parameters differ significantly between blocks "
             f"(p < 0.05). The block matters most for {pname(strong[0]['param'])} "
             f"(V = {strong[0]['v']:.2f}, {strength(strong[0]['v'])}) and least for "
             f"{pname(strong[-1]['param'])} (V = {strong[-1]['v']:.2f}, "
             f"{strength(strong[-1]['v'])}). With thousands of samples even small differences are "
             "significant, so the effect size is the better guide to how much location matters.\n")

    L.append("## 2. Does one sample represent its site?\n")
    L.append("Share of samples whose rating equals the block's most common rating, i.e. the chance "
             "that one randomly chosen sample gives the block's typical rating.\n")
    L += ["| Block | " + " | ".join(PARAMS[p][0] for p in PARAMS) + " |",
          "|---|" + "---|" * len(PARAMS)]
    nd = {(x["block"], x["param"]): x for x in needed}
    for name in blocks:
        L.append(f"| {name} | " + " | ".join(
            f"{pct(nd[(name, p)]['share'])} ({nd[(name, p)]['majority']})" for p in PARAMS) + " |")
    worst = min(needed, key=lambda x: x["share"])
    floor = {p: min(x["share"] for x in needed if x["param"] == p) for p in PARAMS}
    uniform = [p for p in PARAMS if floor[p] >= 0.9]
    first = (f"{' and '.join(pname(p) for p in uniform)} {'is' if len(uniform) == 1 else 'are'} so uniform "
             f"(at least 90 % of samples share the block's rating everywhere) that one sample is enough; "
             if uniform else "")
    L.append(f"\n**Finding:** {first}for other parameters a single sample can easily mislead: at worst "
             f"({worst['block']}, {pname(worst['param'])}) only {pct(worst['share'])} of "
             "samples give the block's usual rating.\n")

    L.append("## 3. How many samples does a site need?\n")
    L.append("Smallest number of random samples whose most common rating matches the block's in "
             "95 % of simulated draws. \"> 200\" means the block's ratings are so evenly split that "
             "even 200 samples are not reliably enough.\n")
    L += ["| Block | " + " | ".join(PARAMS[p][0] for p in PARAMS) + " |",
          "|---|" + "---|" * len(PARAMS)]
    for name in blocks:
        L.append(f"| {name} | " + " | ".join(
            str(nd[(name, p)]["needed"]) if nd[(name, p)]["needed"] else f"> {SIZE_STEPS[-1]}"
            for p in PARAMS) + " |")
    L.append("")
    for p in PARAMS:
        vals = sorted((x["needed"] or math.inf) for x in needed if x["param"] == p)
        med = vals[len(vals) // 2] if len(vals) % 2 else (vals[len(vals) // 2 - 1] + vals[len(vals) // 2]) / 2
        show = lambda v: f"> {SIZE_STEPS[-1]}" if v == math.inf else f"{v:g}"
        L.append(f"- **{PARAMS[p][0]}:** median block needs {show(med)}; "
                 f"range {show(vals[0])} to {show(vals[-1])}")
    L.append("\n**Finding:** the number of readings a site needs depends on how mixed its soil is. "
             "The sensor-based method in this project should take several readings per site, and "
             "more where the ratings are split.\n")

    if stab:
        old, new = cyc_pair
        L.append(f"## 4. Is the pattern stable from year to year?\n")
        L.append(f"Comparison of cycle {old} with {new} for the same {stab[0]['blocks']} blocks: how many "
                 "blocks keep the same most common rating, and the correlation (r) between the two years "
                 "of each block's share of the least favourable rating.\n")
        L += ["| Parameter | Same most common rating | Share compared | Blocks where it rose | r between years |",
              "|---|---|---|---|---|"]
        for s in stab:
            r = "–" if math.isnan(s["r"]) else f"{s['r']:.2f}"
            L.append(f"| {PARAMS[s['param']][0]} | {s['same_majority']} of {s['blocks']} | "
                     f"% {s['worst']} | {s['worse']} of {s['blocks']} | {r} |")
        stable = [pname(s["param"]) for s in stab if s["same_majority"] >= 0.75 * s["blocks"]]
        shifted = [s for s in stab if s["worse"] >= 0.75 * s["blocks"] and s["param"] != "n"]
        L.append(f"\n**Finding:** the most common rating stays the same in at least three quarters of "
                 f"blocks for {', '.join(stable) if stable else 'no parameter'}. Where r is low, "
                 "the ranking of blocks changes between years, partly because different fields "
                 "are sampled each cycle." +
                 "".join(f" The share of {s['worst']} samples for {pname(s['param'])} rose in "
                         f"{s['worse']} of {s['blocks']} blocks; whether this is a real trend or a "
                         "sampling difference needs more cycles to tell." for s in shifted) + "\n")

    L.append("## Limitations\n")
    L.append("- The free dashboard gives rating counts, not measured values, so averages, spreads and a "
             "sensor-error simulation are not possible with this data.")
    L.append("- A block (taluk) is a large area; fields within it can differ a lot.")
    L.append(f"- Cycle {latest} may still be in progress; its counts can change.")
    L.append("- Different farmers' fields are sampled in each cycle, so year-to-year changes mix real "
             "change with sampling differences.")
    L.append("- One published row is internally inconsistent (Nelamangala 2026-27: phosphorus counts "
             "total 822, other parameters 823); it is used as published.")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


def write_tables(path, diffs, needed, stab):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["section", "block", "parameter", "metric", "value"])
        for d in diffs:
            for m in ("chi2", "df", "p", "v"):
                w.writerow(["site_differences", "", d["param"], m, d[m]])
        for x in needed:
            w.writerow(["majority_share", x["block"], x["param"], x["majority"], round(x["share"], 4)])
            w.writerow(["samples_needed", x["block"], x["param"], "needed",
                        x["needed"] if x["needed"] else f">{SIZE_STEPS[-1]}"])
        for s in stab or []:
            w.writerow(["year_stability", "", s["param"], "same_majority", f"{s['same_majority']}/{s['blocks']}"])
            w.writerow(["year_stability", "", s["param"], f"r_share_{s['worst']}", s["r"]])


def draw_charts(out_dir, blocks, latest, cyc_pair, stab):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return []
    paths = []
    colours = {"high": "#2f6f3e", "medium": "#c9a227", "low": "#b4432f",
               "acidic": "#b4432f", "neutral": "#5b8ec4", "alkaline": "#7d4fa0"}
    names = list(blocks)
    fig, grid = plt.subplots(2, 3, figsize=(11, 8.2), sharey=True)
    axes = list(grid.flat)
    axes[-1].axis("off")
    for ax, (p, (label, cats, _)) in zip(axes, PARAMS.items()):
        left = [0.0] * len(names)
        for c in cats:
            vals = [blocks[b][p][c] / sum(blocks[b][p].values()) * 100 for b in names]
            ax.barh(names, vals, left=left, color=colours[c], label=c.capitalize(), edgecolor="white")
            left = [l + v for l, v in zip(left, vals)]
        ax.set_title(label, fontweight="bold", color="#1b3d6d")
        ax.set_xlim(0, 100)
        ax.set_xlabel("% of samples")
        ax.invert_yaxis() if ax is axes[0] else None
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3, frameon=False, fontsize=8)
    fig.suptitle(f"Soil Health Card ratings by block, Bengaluru Urban and Rural, cycle {latest}", fontsize=12)
    fig.tight_layout()
    path = os.path.join(out_dir, "block_ratings.png")
    fig.savefig(path, dpi=140)
    plt.close(fig)
    paths.append(path)

    if stab:
        old, new = cyc_pair
        fig, grid = plt.subplots(2, 3, figsize=(11, 7))
        axes = list(grid.flat)
        axes[-1].axis("off")
        for ax, s in zip(axes, stab):
            xs = [x * 100 for _, x, _ in s["points"]]
            ys = [y * 100 for _, _, y in s["points"]]
            ax.scatter(xs, ys, color="#1b3d6d", zorder=3)
            hi = max(xs + ys + [1]) * 1.1
            ax.plot([0, hi], [0, hi], color="#999", linestyle="--", linewidth=1)
            ax.set_xlim(0, hi)
            ax.set_ylim(0, hi)
            ax.set_xlabel(f"% {s['worst']}, {old}")
            ax.set_title(PARAMS[s["param"]][0], fontweight="bold", color="#1b3d6d")
            ax.grid(linestyle="--", alpha=0.4)
        for ax in (axes[0], axes[3]):
            ax.set_ylabel(f"% in {new}")
        fig.suptitle("Same blocks, two survey cycles (points on the dashed line = no change)", fontsize=11)
        fig.tight_layout()
        path = os.path.join(out_dir, "year_stability.png")
        fig.savefig(path, dpi=140)
        plt.close(fig)
        paths.append(path)
    return paths


def write_dashboard(src, latest, blocks):
    rows = ["block,district,samples," + ",".join(f"{p}_{c}" for p, (_, cats, _) in PARAMS.items() for c in cats)]
    for name, b in blocks.items():
        rows.append(",".join([name, b["district"], str(sum(b["n"].values()))] +
                             [str(b[p][c]) for p, (_, cats, _) in PARAMS.items() for c in cats]))
    total = sum(sum(b["n"].values()) for b in blocks.values())
    path = os.path.join(ROOT, "dashboard", "data.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write("// Generated by analysis/validate_counts.py - Soil Health Card rating counts\n")
        f.write("window.SOIL_COUNTS = " + json.dumps("\n".join(rows)) + ";\n")
        f.write("window.SOIL_COUNTS_LABEL = " + json.dumps(
            f"Soil Health Card lab results, cycle {latest}: {len(blocks)} blocks, {total:,} samples") + ";\n")
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", help="block counts CSV, e.g. data/shc/bengaluru_block_counts.csv")
    ap.add_argument("--out", default=os.path.join(ROOT, "analysis", "output"))
    ap.add_argument("--simulations", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--no-dashboard", action="store_true")
    args = ap.parse_args()

    data = load(args.csv)
    if not data:
        sys.exit("No rows found.")
    cycles = sorted(data, reverse=True)
    data = OrderedDict((c, data[c]) for c in cycles)
    latest = cycles[0]
    blocks = data[latest]
    rng = random.Random(args.seed)

    diffs = site_differences(blocks)
    diffs_old = site_differences(data[cycles[1]]) if len(cycles) > 1 else None
    print("simulating sample sizes ...")
    needed = samples_needed(blocks, rng, args.simulations)
    cyc_pair, stab = year_stability(data)

    os.makedirs(args.out, exist_ok=True)
    report = os.path.join(args.out, "validation_report.md")
    write_report(report, args.csv, data, latest, diffs, diffs_old, needed, cyc_pair, stab)
    tables = os.path.join(args.out, "validation_tables.csv")
    write_tables(tables, diffs, needed, stab)
    charts = draw_charts(args.out, blocks, latest, cyc_pair, stab)

    for d in diffs:
        print(f"  {PARAMS[d['param']][0]:<15} chi2={d['chi2']:8.1f}  df={d['df']:2}  "
              f"p={d['p']:.2e}  V={d['v']:.2f} ({strength(d['v'])})")
    print(f"\nReport : {report}\nTables : {tables}")
    print("Charts : " + (", ".join(charts) if charts else "skipped (pip install matplotlib)"))
    if not args.no_dashboard:
        print(f"Dashboard data: {write_dashboard(args.csv, latest, blocks)}")


if __name__ == "__main__":
    main()
