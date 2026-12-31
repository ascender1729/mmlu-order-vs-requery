"""Exam construction, prompting, answer extraction and cache keys.

These functions are byte-for-byte the logic used for the September 2026 run
(run_mmlu_v2.py). Changing any of them changes the cache keys or the scoring,
so the shipped correctness table would no longer match a re-run.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
from pathlib import Path

N_UNSEEDED = 6
N_SEEDED = 3
SEEDED_BUILD = 42
UNSEEDED_BASE = 2000

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def load_items(path: str | Path | None = None) -> list[dict]:
    p = Path(path) if path else DATA_DIR / "mmlu_items.json"
    return json.loads(p.read_text(encoding="utf-8"))


def build(items: list[dict], seed: int) -> list[tuple[str, list[str], str]]:
    """One exam: every item with its four options shuffled by `seed`.

    Returns (question, options, gold_letter) per item.
    """
    rng = random.Random(seed)
    exam = []
    for it in items:
        idx = list(range(4))
        rng.shuffle(idx)
        opts = [it["choices"][i] for i in idx]
        exam.append((it["q"], opts, chr(ord("A") + idx.index(it["answer_idx"]))))
    return exam


def prompt_of(q: str, opts: list[str]) -> str:
    lab = "\n".join(f"{chr(ord('A') + i)}. {o}" for i, o in enumerate(opts))
    return f"{q}\n{lab}\n\nThink briefly, then end with 'Answer: X' where X is A, B, C, or D."


_PATTERNS = (
    r"answer\s*(?:is)?\s*[:\-]?\s*\(?([ABCD])\)?",
    r"\\boxed\{([ABCD])\}",
    r"\*\*([ABCD])\*\*",
    r"(?:^|\n)\s*\(?([ABCD])\)?\s*(?:$|\n|\.)",
)


def extract(text: str | None) -> str:
    """Last matching answer letter, trying patterns in priority order; '?' if none."""
    t = (text or "").strip()
    for pat in _PATTERNS:
        m = list(re.finditer(pat, t, re.IGNORECASE))
        if m:
            return m[-1].group(1).upper()
    letters = re.findall(r"\b([ABCD])\b", t)
    return letters[-1] if letters else "?"


def arms() -> list[tuple[str, int, int]]:
    """(arm, build_seed, rep). u*: six distinct option orders. s*: one order asked three times."""
    out = [(f"u{s}", UNSEEDED_BASE + s, 0) for s in range(N_UNSEEDED)]
    out += [(f"s{r}", SEEDED_BUILD, r) for r in range(N_SEEDED)]
    return out


def key(model_id: str, prompt: str, rep: int) -> str:
    # rep is in the key so each re-ask is a real new call, not a cache hit.
    return hashlib.sha1(f"{model_id}\x00{rep}\x00{prompt}".encode()).hexdigest()
