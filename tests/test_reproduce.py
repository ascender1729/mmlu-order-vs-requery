"""The shipped table must reproduce the September 2026 analysis exactly."""
import json
from functools import lru_cache
from pathlib import Path

from ordernoise import exam
from ordernoise.analyze import analyze, flips_of
from ordernoise.table import build_table

ROOT = Path(__file__).resolve().parents[1]


def _table():
    return json.loads((ROOT / "data" / "correctness_v2.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _analysis():
    # The bootstrap takes about a minute; compute it once for all tests.
    return analyze(_table())


def test_analysis_matches_reference_exactly():
    ref = json.loads((ROOT / "results" / "analysis_v2_reference.json").read_text(encoding="utf-8"))
    assert _analysis() == ref


def test_headline_numbers():
    res = _analysis()
    assert len(res) == 12
    flips = flips_of(res, [f"u{i}" for i in range(6)])
    assert len(flips) == 8
    assert max(g for _, _, g in flips) < 0.058
    assert round(max(r["excess"] for r in res.values()), 3) == 0.126
    assert res["claude-haiku-4.5"]["requery_dis"] == 0.0


def test_table_builder_on_synthetic_cache():
    items = exam.load_items()[:3]
    mid = "m"
    cache = {}
    for _, seed, rep in exam.arms():
        for q, opts, letter in exam.build(items, seed):
            cache[exam.key(mid, exam.prompt_of(q, opts), rep)] = f"Answer: {letter}"
    t = build_table(cache, items, {"m": mid})
    assert t["models"]["m"]["rows"] == [[1] * 9] * 3
    t2 = build_table({}, items, {"m": mid})
    assert t2["models"]["m"]["rows"] == [[None] * 9] * 3
