"""Disagreement statistics, item bootstrap, Wilson interval and rank-flip count.

A table is a list over items; rows[i][arm] is 1 (correct), 0 (wrong) or None
(missing call or unparsed answer). None cells are dropped pairwise, never
counted as wrong.
"""
from __future__ import annotations

import itertools
import math
import random

Rows = list[dict[str, int | None]]

B = 2000
BOOT_SEED = 0


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


def dis(rows: Rows, arms: list[str], idx: list[int]) -> float | None:
    """Mean over arm pairs of the share of items whose correctness differs.

    Averaging over pairs keeps the value comparable between 6 orderings and 3 re-asks.
    """
    vals = []
    for a, b in itertools.combinations(arms, 2):
        pair = [(rows[i][a], rows[i][b]) for i in idx
                if rows[i][a] is not None and rows[i][b] is not None]
        if pair:
            vals.append(sum(x != y for x, y in pair) / len(pair))
    return sum(vals) / len(vals) if vals else None


def acc(rows: Rows, arms: list[str], idx: list[int]) -> float | None:
    xs = [rows[i][a] for i in idx for a in arms if rows[i][a] is not None]
    return sum(xs) / len(xs) if xs else None


def stats(rows: Rows, order_arms: list[str], requery_arms: list[str], idx: list[int]) -> dict:
    o, r = dis(rows, order_arms, idx), dis(rows, requery_arms, idx)
    return {"acc": acc(rows, order_arms, idx), "order_dis": o, "requery_dis": r,
            "excess": (o - r) if o is not None and r is not None else None}


def boot(rows: Rows, order_arms: list[str], requery_arms: list[str],
         b: int = B, seed: int = BOOT_SEED) -> dict:
    """Percentile CIs from resampling items with replacement (items are the cluster)."""
    n = len(rows)
    rng = random.Random(seed)
    draws: dict[str, list[float]] = {k: [] for k in ("acc", "order_dis", "requery_dis", "excess")}
    for _ in range(b):
        idx = [rng.randrange(n) for _ in range(n)]
        s = stats(rows, order_arms, requery_arms, idx)
        for k in draws:
            if s[k] is not None:
                draws[k].append(s[k])
    ci = {}
    for k, xs in draws.items():
        xs.sort()
        ci[k] = [xs[int(0.025 * len(xs))], xs[int(0.975 * len(xs)) - 1]] if xs else None
    return ci


def rank_flips(per_arm_acc: dict[str, dict[str, float]], mean_acc: dict[str, float],
               order_arms: list[str]) -> list[tuple[str, str, float]]:
    """Model pairs whose strict order differs between at least two orderings.

    Ties in an ordering are ignored. Returns (a, b, |mean accuracy gap|).
    """
    names = list(per_arm_acc)
    flips = []
    for a, b in itertools.combinations(names, 2):
        signs = {(per_arm_acc[a][u] > per_arm_acc[b][u]) - (per_arm_acc[a][u] < per_arm_acc[b][u])
                 for u in order_arms}
        signs.discard(0)
        if len(signs) > 1:
            flips.append((a, b, abs(mean_acc[a] - mean_acc[b])))
    return flips
