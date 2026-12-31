import math

from ordernoise.stats import acc, boot, dis, rank_flips, stats, wilson

ROWS = [{"u0": 1, "u1": 0, "s0": 1, "s1": 1},
        {"u0": 1, "u1": 1, "s0": 0, "s1": 0},
        {"u0": None, "u1": 1, "s0": 1, "s1": 0},
        {"u0": 0, "u1": 0, "s0": 1, "s1": 1}]
IDX = list(range(4))


def test_dis_drops_none_pairwise():
    # u pair: items 0,1,3 usable, item 0 differs -> 1/3
    assert math.isclose(dis(ROWS, ["u0", "u1"], IDX), 1 / 3)
    # s pair: all 4 usable, item 2 differs -> 1/4
    assert math.isclose(dis(ROWS, ["s0", "s1"], IDX), 1 / 4)


def test_dis_none_when_no_pairs():
    assert dis(ROWS, ["u0"], IDX) is None


def test_acc_ignores_none():
    assert math.isclose(acc(ROWS, ["u0"], IDX), 2 / 3)


def test_stats_excess():
    s = stats(ROWS, ["u0", "u1"], ["s0", "s1"], IDX)
    assert math.isclose(s["excess"], 1 / 3 - 1 / 4)


def test_boot_is_seeded_and_brackets_point():
    a = boot(ROWS, ["u0", "u1"], ["s0", "s1"], b=300)
    assert a == boot(ROWS, ["u0", "u1"], ["s0", "s1"], b=300)
    lo, hi = a["acc"]
    assert lo <= acc(ROWS, ["u0", "u1"], IDX) <= hi


def test_wilson_known_value():
    lo, hi = wilson(50, 100)
    assert math.isclose(lo, 0.4038, abs_tol=1e-4) and math.isclose(hi, 0.5962, abs_tol=1e-4)
    assert wilson(0, 0) == (0.0, 1.0)
    assert wilson(0, 10)[0] == 0


def test_rank_flips():
    per = {"a": {"u0": 0.5, "u1": 0.6}, "b": {"u0": 0.55, "u1": 0.55}, "c": {"u0": 0.9, "u1": 0.9}}
    mean = {k: sum(v.values()) / 2 for k, v in per.items()}
    flips = rank_flips(per, mean, ["u0", "u1"])
    assert [(a, b) for a, b, _ in flips] == [("a", "b")]


def test_rank_flips_ignores_ties():
    per = {"a": {"u0": 0.5, "u1": 0.5}, "b": {"u0": 0.5, "u1": 0.6}}
    assert rank_flips(per, {"a": 0.5, "b": 0.55}, ["u0", "u1"]) == []
