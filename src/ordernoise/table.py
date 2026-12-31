"""Turn a raw response cache into the per-item correctness table shipped in data/.

The raw cache (about 30 MB of model text) is not in this repo; the table is
enough to reproduce every number in results/.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import exam
from .models import MODELS


def correctness_rows(cache: dict[str, str], model_id: str, items: list[dict]) -> list[list[int | None]]:
    arm_list = exam.arms()
    rows: list[list[int | None]] = [[None] * len(arm_list) for _ in items]
    for j, (_, seed, rep) in enumerate(arm_list):
        for i, (q, opts, letter) in enumerate(exam.build(items, seed)):
            out = cache.get(exam.key(model_id, exam.prompt_of(q, opts), rep))
            a = exam.extract(out) if out is not None else "?"
            rows[i][j] = None if a not in "ABCD" else int(a == letter)
    return rows


def build_table(cache: dict[str, str], items: list[dict], models: dict[str, str] = MODELS) -> dict:
    return {
        "arms": [a for a, _, _ in exam.arms()],
        "n_items": len(items),
        "models": {name: {"model_id": mid, "rows": correctness_rows(cache, mid, items)}
                   for name, mid in models.items()},
    }


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cache", type=Path)
    ap.add_argument("-o", "--out", type=Path, default=exam.DATA_DIR / "correctness_v2.json")
    args = ap.parse_args(argv)
    cache = json.loads(args.cache.read_text(encoding="utf-8"))
    table = build_table(cache, exam.load_items())
    args.out.write_text(json.dumps(table, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
