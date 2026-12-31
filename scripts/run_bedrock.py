#!/usr/bin/env python3
"""Re-run the model calls on Amazon Bedrock (PAID; needs AWS credentials and model access).

This is the September 2026 runner with the account-specific S3 bucket removed.
Set BUCKET to also checkpoint the cache to S3. Failures are never cached, so a
rerun retries them. Afterwards: python -m ordernoise.table <cache> && python -m ordernoise.analyze
"""
import json
import os
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ordernoise import exam  # noqa: E402
from ordernoise.models import MODELS, NO_TEMP  # noqa: E402

REGION = os.environ.get("AWS_REGION", "us-east-1")
BUCKET = os.environ.get("BUCKET")
WORKERS = int(os.environ.get("WORKERS", "24"))
CACHE_FP = Path(os.environ.get("CACHE", "mmlu_cache_v2.json"))
ITEMS = exam.load_items()

_lock = threading.Lock()
_cache = json.loads(CACHE_FP.read_text(encoding="utf-8")) if CACHE_FP.exists() else {}
_done = [0]


def clients():
    import boto3
    from botocore.config import Config
    br = boto3.client("bedrock-runtime", region_name=REGION,
                      config=Config(retries={"max_attempts": 10, "mode": "adaptive"},
                                    max_pool_connections=WORKERS + 4))
    return br, (boto3.client("s3", region_name=REGION) if BUCKET else None)


def checkpoint(s3):
    with _lock:
        snap = dict(_cache)
    CACHE_FP.write_text(json.dumps(snap), encoding="utf-8")
    if s3:
        s3.upload_file(str(CACHE_FP), BUCKET, CACHE_FP.name)


def invoke(br, s3, mid, prompt, rep):
    k = exam.key(mid, prompt, rep)
    with _lock:
        if k in _cache:
            return
    cfg = {"maxTokens": 1024}
    if mid not in NO_TEMP:
        cfg["temperature"] = 0.0
    for a in range(8):
        try:
            r = br.converse(modelId=mid, messages=[{"role": "user", "content": [{"text": prompt}]}],
                            inferenceConfig=cfg)
            out = r["output"]["message"]["content"][-1]["text"].strip()
            with _lock:
                _cache[k] = out
                _done[0] += 1
                n = _done[0]
            if n % 200 == 0:
                checkpoint(s3)
                print(f"  [{time.strftime('%H:%M:%S')}] {n} new calls", flush=True)
            return
        except Exception:
            time.sleep(min(60, 2 ** a))


def main(names):
    br, s3 = clients()
    tasks = [(MODELS[n], exam.prompt_of(q, o), rep)
             for n in names for _, seed, rep in exam.arms() for q, o, _ in exam.build(ITEMS, seed)]
    todo = [t for t in dict.fromkeys(tasks) if exam.key(*t) not in _cache]
    random.Random(7).shuffle(todo)  # spread load across per-model quotas
    print(f"{len(tasks)} tasks, {len(todo)} not cached, {WORKERS} workers", flush=True)
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        for f in as_completed([ex.submit(invoke, br, s3, *t) for t in todo]):
            f.result()
    checkpoint(s3)


if __name__ == "__main__":
    main(sys.argv[1:] or list(MODELS))
