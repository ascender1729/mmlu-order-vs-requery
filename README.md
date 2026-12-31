# mmlu-order-vs-requery

Code and data for a small study: on 240 MMLU items and 12 models, how often does a model's correctness on an item change when only the answer-option order changes, compared with simply asking the same question again in the same order?

Summary: [owner to write]

## What is in the repo

1. `data/mmlu_items.json`: the 240 MMLU items used (40 each from college_chemistry, college_mathematics, college_physics, econometrics, formal_logic, professional_law). MMLU is MIT-licensed (Hendrycks et al.).
2. `data/correctness_v2.json`: for each model, item and arm, 1 (correct), 0 (wrong) or null (answer could not be parsed). Derived from the raw responses; the raw model text (about 30 MB) is not included.
3. `src/ordernoise/`: exam construction, prompt, answer extraction (`exam.py`), statistics (`stats.py`), table builder (`table.py`) and the offline analysis (`analyze.py`).
4. `scripts/run_bedrock.py`: the runner that made the model calls (Amazon Bedrock, paid, needs AWS credentials and model access).
5. `results/analysis_v2_reference.json`: the analysis output from September 2026. A test checks that the code in this repo reproduces it exactly.

## Design

1. Arms: six exams that differ only in option order (seeds 2000 to 2005, arms u0 to u5), and one fixed order (seed 42) asked three times (arms s0 to s2). Temperature 0 for every model except claude-opus-4.8, which rejected an explicit temperature and ran at its default.
2. Prompt: the question, options labelled A to D, then "Think briefly, then end with 'Answer: X' where X is A, B, C, or D." Max 1024 output tokens.
3. Order disagreement: mean over the 15 pairs of ordering arms of the share of items whose correctness differs. Re-ask disagreement: the same over the 3 pairs of re-ask arms. Excess = order disagreement minus re-ask disagreement.
4. Intervals: item-level bootstrap (2000 resamples of the 240 items, seed 0), percentile 95% intervals.
5. Rank flips: a model pair counts as flipped if the strict accuracy order of the two models differs between at least two of the six orderings.

## Results (from results/analysis_v2_reference.json)

| Model | Accuracy (mean of 6 orderings) | Order disagreement | Re-ask disagreement | Excess (order minus re-ask) | Excess 95% CI | Parse rate |
|---|---|---|---|---|---|---|
| llama3.1-8b | 0.484 | 0.269 | 0.143 | +0.126 | [+0.081, +0.171] | 0.975 |
| llama4-scout-17b | 0.758 | 0.142 | 0.069 | +0.073 | [+0.043, +0.105] | 0.991 |
| llama3.3-70b | 0.701 | 0.134 | 0.079 | +0.056 | [+0.020, +0.090] | 0.991 |
| llama4-maverick | 0.831 | 0.085 | 0.062 | +0.023 | [-0.002, +0.048] | 0.993 |
| claude-haiku-4.5 | 0.857 | 0.083 | 0.000 | +0.083 | [+0.062, +0.107] | 0.999 |
| claude-sonnet-4.5 | 0.896 | 0.046 | 0.031 | +0.015 | [-0.005, +0.036] | 1.000 |
| claude-opus-4.8 | 0.905 | 0.028 | 0.025 | +0.003 | [-0.011, +0.016] | 1.000 |
| qwen3-32b | 0.782 | 0.095 | 0.099 | -0.004 | [-0.033, +0.026] | 0.983 |
| qwen3-next-80b | 0.834 | 0.103 | 0.087 | +0.017 | [-0.014, +0.046] | 0.981 |
| deepseek-v3.2 | 0.859 | 0.064 | 0.071 | -0.006 | [-0.029, +0.015] | 0.991 |
| kimi-k2.5 | 0.874 | 0.077 | 0.045 | +0.032 | [+0.013, +0.052] | 0.993 |
| mistral-large-3 | 0.800 | 0.118 | 0.027 | +0.091 | [+0.063, +0.120] | 0.994 |

Rank flips: 8 of the 66 model pairs flip across orderings; every flipped pair has a mean accuracy gap of 0.057 or less.

## Reproduce

```
uv venv && uv pip install -e ".[dev,fig]"
python -m ordernoise.analyze --out results/analysis_v2.json --fig   # offline, about a minute
pytest
```

Re-running the model calls (paid): `pip install boto3`, then `python scripts/run_bedrock.py [model ...]`, `python -m ordernoise.table mmlu_cache_v2.json`, `python -m ordernoise.analyze`. Bedrock model versions change over time, so a re-run will not match exactly.

## Limits

1. One benchmark (MMLU), six subjects, 240 items, one prompt template, one answer parser. The script that sampled the 240 items is not available; the items are shipped as used.
2. Ordering arms all use re-ask index 0, so when two orderings happen to give an item the same option order (141 of 3,600 item-pair comparisons, 3.9%), the same cached response is scored twice. This can only lower order disagreement, so the excess column is, if anything, slightly understated.
3. claude-opus-4.8 ran at its default temperature, so its re-ask disagreement is not a temperature-0 figure.
4. Unparsed answers are dropped pairwise, not scored as wrong. Parse rates are in the table.
5. Calls were made through Amazon Bedrock in September 2026; provider-side model versions are not pinned beyond the Bedrock model ids in `src/ordernoise/models.py`.
6. Option-order sensitivity in multiple-choice LLM evaluation is already documented, for example Pezeshkpour and Hruschka, "Large Language Models Sensitivity to The Order of Options in Multiple-Choice Questions", arXiv:2308.11483 (2023). This repo adds a same-order re-ask baseline on a fixed item set; it does not claim the effect itself is new.

## Licence

Code: MIT (LICENSE). Data: items MIT (MMLU); the correctness table CC BY 4.0. Model outputs remain subject to each provider's terms.
