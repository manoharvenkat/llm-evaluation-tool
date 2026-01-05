from __future__ import annotations

import argparse
from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

from src.utils import load_jsonl

# average
def safe_avg(values: List[float]):
    if not values:
        return None
    return sum(values) / len(values)

# makes one summary dict for scored rows
def summarize(rows: List[Dict[str, Any]]) :
    n = len(rows)
    if n == 0:
        return {"n": 0}
    # metrics for each row
    must_keep_coverage = [float(r.get("must_keep_coverage", 0.0)) for r in rows]
    violation = [1.0 if int(r.get("violation_count", 0)) > 0 else 0.0 for r in rows]
    wc = [int(r.get("word_count", 0)) for r in rows]
    greet = [1.0 if r.get("has_greeting") else 0.0 for r in rows]
    close = [1.0 if r.get("has_closing") else 0.0 for r in rows]
    too_long = [1.0 if r.get("too_long") else 0.0 for r in rows]

    summary = {
        "n": n,
        "avg_must_keep_coverage": round(safe_avg(must_keep_coverage) or 0.0, 4),
        "violation_rate": round(safe_avg(violation) or 0.0, 4),
        "avg_word_count": round(safe_avg([float(x) for x in wc]) or 0.0, 2),
        "greeting_rate": round(safe_avg(greet) or 0.0, 4),
        "closing_rate": round(safe_avg(close) or 0.0, 4),
        "too_long_rate": round(safe_avg(too_long) or 0.0, 4),
    }

    # judge metrics - optional
    judge_tone = [r.get("judge_tone") for r in rows if r.get("judge_tone") is not None]
    judge_meaning = [r.get("judge_meaning_preserved") for r in rows if r.get("judge_meaning_preserved") is not None]
    judge_new_facts = [1.0 if r.get("judge_new_facts") else 0.0 for r in rows if r.get("judge_new_facts") is not None]
    judge_errors = [1.0 if r.get("judge_error") else 0.0 for r in rows if "judge_error" in r]
    
    # judge averages
    if judge_tone:
        summary["avg_judge_tone"] = round(safe_avg([float(x) for x in judge_tone]) or 0.0, 3)
    if judge_meaning:
        summary["avg_judge_meaning_preserved"] = round(safe_avg([float(x) for x in judge_meaning]) or 0.0, 3)
    if judge_new_facts:
        summary["judge_new_facts_rate"] = round(safe_avg(judge_new_facts) or 0.0, 4)
    if judge_errors:
        summary["judge_error_rate"] = round(safe_avg(judge_errors) or 0.0, 4)

    return summary

# groups by the bucket field
def by_bucket(rows: List[Dict[str, Any]]) :
    buckets = defaultdict(list)
    for r in rows:
        buckets[r.get("bucket", "unknown")].append(r)
    return dict(buckets)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--v1_scores", required=True)
    parser.add_argument("--v2_scores", required=True)
    args = parser.parse_args()

    v1_rows = load_jsonl(args.v1_scores)
    v2_rows = load_jsonl(args.v2_scores)

    # overall comparison
    print("\nOVERALL")
    print("v1:", summarize(v1_rows))
    print("v2:", summarize(v2_rows))

    # bucket wise comparison
    print("\nBY BUCKET")
    v1_b = by_bucket(v1_rows)
    v2_b = by_bucket(v2_rows)
    all_buckets = sorted(set(v1_b.keys()) | set(v2_b.keys()))

    for b in all_buckets:
        print(f"\nBucket: {b}")
        print("  v1:", summarize(v1_b.get(b, [])))
        print("  v2:", summarize(v2_b.get(b, [])))


if __name__ == "__main__":
    main()
