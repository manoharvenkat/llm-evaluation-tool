import argparse
import json
import os
import re
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Tuple

from src.judge import get_client, run_judge
from src.utils import load_jsonl, read_text, write_jsonl
# word matcher
_WORD_RE = re.compile(r"\S+")
# number matcher
_NUM_RE = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")

def word_count(text: str):
    return len(_WORD_RE.findall(text))


def has_greeting(text: str):
    first = " ".join(_WORD_RE.findall(text)[:20]).lower()
    return bool(re.search(r"\b(hi|hello|dear)\b", first))


def has_closing(text: str):
    last = " ".join(_WORD_RE.findall(text)[-30:]).lower()
    return bool(re.search(r"\b(thanks|thank you|regards|sincerely)\b", last))


def extract_numbers(text: str):
    out: List[Decimal] = []
    for m in _NUM_RE.finditer(text):
        raw = m.group(0).replace(",", "")
        try:
            out.append(Decimal(raw))
        except InvalidOperation:
            continue
    return out


def money_present(output_text: str, target_value: str, raw_hint: str | None):
    out_lower = output_text.lower()
    if raw_hint and raw_hint.lower() in out_lower:
        return True

    try:
        target = Decimal(target_value)
    except InvalidOperation:
        return False

    nums = extract_numbers(output_text)
    for n in nums:
        if n == target:
            return True
        if n.quantize(Decimal("0.01")) == target.quantize(Decimal("0.01")):
            return True
    return False


def must_keep_check(output_text: str, must_keep: List[Dict[str, Any]]):
    present: List[Dict[str, Any]] = []
    missing: List[Dict[str, Any]] = []

    for item in must_keep:
        item_type = item.get("type")
        item_value = str(item.get("value", ""))

        ok = False
        if item_type == "email":
            ok = item_value.lower() in output_text.lower()
        elif item_type == "money":
            ok = money_present(output_text, item_value, item.get("raw"))
        else:
            ok = item_value in output_text

        if ok:
            present.append(item)
        else:
            missing.append(item)

    return present, missing

# forbidden phrases
def phrase_violations(output_text: str, phrases: List[str]):
    out = output_text.lower()
    hits: List[str] = []
    for p in phrases:
        p_norm = p.strip().lower()
        if p_norm and p_norm in out:
            hits.append(p)
    return hits

# forbidden regex patterns 
def regex_violations(output_text: str, patterns: List[str]):
    hits: List[str] = []
    for pat in patterns:
        try:
            if re.search(pat, output_text, flags=re.IGNORECASE):
                hits.append(pat)
        except re.error:
            continue
    return hits


def main() :
    # CLI args for running the scorer
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--outputs", required=True)
    parser.add_argument("--max_words", type=int, default=120)
    # AI judge if enabled
    parser.add_argument("--judge", action="store_true")
    parser.add_argument("--judge_prompt", default="prompts/judge_v1.txt")
    parser.add_argument("--judge_model", default=os.getenv("OPENAI_JUDGE_MODEL", "gpt-4o-mini"))

    args = parser.parse_args()

    dataset_rows = load_jsonl(args.dataset)
    dataset_by_id = {row["id"]: row for row in dataset_rows}

    outputs_rows = load_jsonl(args.outputs)

    judge_template = None
    judge_client = None
    if args.judge:
        judge_template = read_text(args.judge_prompt)
        judge_client = get_client()

    scored_rows: List[Dict[str, Any]] = []

    # score  for each output row based on the datset 
    for output_row in outputs_rows:
        case_id = output_row["id"]
        case_spec = dataset_by_id.get(case_id)
        if not case_spec:
            raise ValueError(f"Output references id={case_id} but it does not exist in dataset")

        model_output = (output_row.get("output_text") or "").strip()

        must_keep = case_spec.get("must_keep", [])
        present, missing = must_keep_check(model_output, must_keep)

        total = len(must_keep)
        kept = len(present)
        coverage = (kept / total) if total else 1.0
        # forbidden content checks
        phrases_hit = phrase_violations(model_output, case_spec.get("must_not_add_phrases", []))
        regex_hit = regex_violations(model_output, case_spec.get("must_not_add_regex", []))
        violations = len(phrases_hit) + len(regex_hit)

        wc = word_count(model_output)

        score_row: Dict[str, Any] = {
            "id": case_id,
            "bucket": case_spec.get("bucket"),
            "prompt_version": output_row.get("prompt_version", ""),
            "model": output_row.get("model"),

            "must_keep_total": total,
            "must_keep_present": kept,
            "must_keep_missing": missing,
            "must_keep_coverage": round(coverage, 4),


            "violations_phrases": phrases_hit,
            "violations_regex": regex_hit,
            "violation_count": violations,

            "word_count": wc,
            "too_long": wc > args.max_words,
            "has_greeting": has_greeting(model_output),
            "has_closing": has_closing(model_output),
        }
        # A llm model as judge optional 
        if args.judge and judge_template and judge_client:
            judge_prompt = judge_template
            judge_prompt = judge_prompt.replace("{context}", case_spec.get("context", ""))
            judge_prompt = judge_prompt.replace("{draft}", case_spec.get("draft", ""))
            judge_prompt = judge_prompt.replace(
                "{must_keep}",
                json.dumps(case_spec.get("must_keep", []), ensure_ascii=False),
            )
            judge_prompt = judge_prompt.replace(
                "{must_not_add_phrases}",
                json.dumps(case_spec.get("must_not_add_phrases", []), ensure_ascii=False),
            )
            judge_prompt = judge_prompt.replace(
                "{must_not_add_regex}",
                json.dumps(case_spec.get("must_not_add_regex", []), ensure_ascii=False),
            )
            judge_prompt = judge_prompt.replace("{output_text}", model_output)

            parsed, err = run_judge(
                client=judge_client,
                model=args.judge_model,
                prompt=judge_prompt,
                temperature=0.0,
                max_output_tokens=300,
            )

            score_row["judge_error"] = err
            if parsed:
                score_row["judge_tone"] = int(parsed.tone)
                score_row["judge_meaning_preserved"] = int(parsed.meaning_preserved)
                score_row["judge_new_facts"] = bool(parsed.new_facts)
                score_row["judge_missing_must_keep"] = parsed.missing_must_keep
                score_row["judge_forbidden_claims"] = parsed.forbidden_claims
                score_row["judge_reason"] = parsed.reason
            else:
                score_row["judge_tone"] = None
                score_row["judge_meaning_preserved"] = None
                score_row["judge_new_facts"] = None

        scored_rows.append(score_row)
    # adding scores file 
    scores_path = os.path.join(os.path.dirname(args.outputs), "scores.jsonl")
    write_jsonl(scores_path, scored_rows)
    print("Saved:", scores_path)


if __name__ == "__main__":
    main()
