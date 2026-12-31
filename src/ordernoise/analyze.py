"""Offline analysis: correctness table -> analysis JSON (+ optional figure). No model calls."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import exam
from .stats import acc, boot, rank_flips, stats

ROOT = Path(__file__).resolve().parents[2]


def rows_for(model: dict, arm_names: list[str]) -> list[dict[str, int | None]]:
    return [dict(zip(arm_names, r)) for r in model["rows"]]


def analyze(table: dict) -> dict:
    arm_names = table["arms"]
    order_arms = [a for a in arm_names if a.startswith("u")]
    requery_arms = [a for a in arm_names if a.startswith("s")]
    res = {}
    for name, model in table["models"].items():
        rows = rows_for(model, arm_names)
        cells = sum(1 for r in rows for a in r if r[a] is not None)
        if cells < 0.5 * len(rows) * len(arm_names):
            continue  # model not run or mostly missing
        idx = list(range(len(rows)))
        s = stats(rows, order_arms, requery_arms, idx)
        s["ci"] = boot(rows, order_arms, requery_arms)
        s["parse_rate"] = cells / (len(rows) * len(arm_names))
        s["per_arm_acc"] = {a: acc(rows, [a], idx) for a in order_arms + requery_arms}
        res[name] = s
    return res


def flips_of(res: dict, order_arms: list[str]) -> list[tuple[str, str, float]]:
    return rank_flips({n: r["per_arm_acc"] for n, r in res.items()},
                      {n: r["acc"] for n, r in res.items()}, order_arms)


def figure(res: dict, out_stem: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "serif", "font.size": 8,
                         "axes.spines.top": False, "axes.spines.right": False})
    orange, blue = "#D55E00", "#0072B2"  # Okabe-Ito
    order = sorted(res, key=lambda n: res[n]["acc"])
    fig, ax = plt.subplots(figsize=(6.6, 0.32 * len(order) + 1.2))
    for y, n in enumerate(order):
        for k, col, dy in (("order_dis", orange, 0.12), ("requery_dis", blue, -0.12)):
            v, (lo, hi) = res[n][k], res[n]["ci"][k]
            ax.errorbar(v, y + dy, xerr=[[v - lo], [hi - v]], fmt="o", ms=3.5,
                        color=col, capsize=2, lw=0.9)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([f"{n}  (acc {res[n]['acc']:.2f})" for n in order], fontsize=7)
    ax.set_xlabel("share of items whose correctness differs between two runs (item-bootstrap 95% CI)")
    ax.plot([], [], "o", color=orange, label="different option order")
    ax.plot([], [], "o", color=blue, label="same order, asked again")
    ax.legend(frameon=False, loc="center right", fontsize=7)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(f"{out_stem}.{ext}", dpi=200)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--table", type=Path, default=exam.DATA_DIR / "correctness_v2.json")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "analysis_v2.json")
    ap.add_argument("--fig", action="store_true", help="also write results/fig_order_vs_requery.{pdf,png}")
    args = ap.parse_args(argv)
    table = json.loads(args.table.read_text(encoding="utf-8"))
    res = analyze(table)
    args.out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    order_arms = [a for a in table["arms"] if a.startswith("u")]
    flips = flips_of(res, order_arms)
    for n, s in res.items():
        print(f"{n:18} acc {s['acc']:.3f}  order-dis {s['order_dis']:.3f}  "
              f"requery-dis {s['requery_dis']:.3f}  excess {s['excess']:+.3f} "
              f"CI {[round(x, 3) for x in s['ci']['excess']]}  parse {s['parse_rate']:.3f}")
    k = len(res)
    print(f"\nmodel pairs whose ranking flips across orderings: {len(flips)}/{k * (k - 1) // 2}")
    for a, b, g in flips:
        print(f"  {a} vs {b} (mean gap {g:.3f})")
    if args.fig:
        figure(res, args.out.parent / "fig_order_vs_requery")


if __name__ == "__main__":
    main()
