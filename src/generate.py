import argparse
import json
import time
import os
from dotenv import load_dotenv
from openai import OpenAI
from tqdm import tqdm

# Import
from src.utils import (
    append_jsonl,
    ensure_dir,
    read_text,
    get_file_hash,
    clean_filename,
    get_timestamp,
    write_jsonl,
    load_jsonl,
)

def create_prompt(template, row):
    # inject into the template the json dumps
    must_keep = json.dumps(row.get("must_keep", []), ensure_ascii=False)
    phrases = json.dumps(row.get("must_not_add_phrases", []), ensure_ascii=False)
    regex = json.dumps(row.get("must_not_add_regex", []), ensure_ascii=False)
    # simple string replace
    prompt = template
    prompt = prompt.replace("{context}", row.get("context", ""))
    prompt = prompt.replace("{draft}", row.get("draft", ""))
    prompt = prompt.replace("{must_keep}", must_keep)
    prompt = prompt.replace("{must_not_add_phrases}", phrases)
    prompt = prompt.replace("{must_not_add_regex}", regex)
    return prompt

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--version", required=True, help="e.g. v1 or v2")
    parser.add_argument("--model", default="gpt-4o-mini")
    parser.add_argument("--debug", action="store_true", help="Save prompt text in output")
    args = parser.parse_args()
    # pulls open_ai_api key 
    load_dotenv()
    client = OpenAI()

    print(f"Loading data from {args.dataset} ...")
    data = load_jsonl(args.dataset)
    template_text = read_text(args.prompt)

    dataset_hash = get_file_hash(args.dataset)[:8]
    prompt_hash = get_file_hash(args.prompt)[:8]
    run_id = f"{args.version}_{clean_filename(args.model)}_{get_timestamp()}_{dataset_hash}_{prompt_hash}"

    run_dir = os.path.join("runs", run_id)
    ensure_dir(run_dir)

    outputs_path = os.path.join(run_dir, "outputs.jsonl")

    config = {
        "run_id": run_id,
        "dataset": args.dataset,
        "prompt": args.prompt,
        "version": args.version,
        "model": args.model,
        "dataset_hash": dataset_hash,
        "prompt_hash": prompt_hash,
    }
    # saving config next to outputs
    write_jsonl(os.path.join(run_dir, "config.jsonl"), [config])

    print(f"Generating outputs for {len(data)} items...")

    for row in tqdm(data):
        prompt = create_prompt(template_text, row)

        start = time.time()
        output_text = ""

        try:
            response = client.responses.create(
                model=args.model,
                input=[{"role": "user", "content": prompt}],
                temperature=0,
                max_output_tokens=250
            )
            output_text = response.output_text.strip()
        except Exception as e:
            print(f"Error generating for ID {row['id']}: {e}")

        latency = int((time.time() - start) * 1000)
        # one record per dataset row
        record = {
            "id": row["id"],
            "bucket": row.get("bucket"),
            "prompt_version": args.version,
            "model": args.model,
            "latency_ms": latency,
            "output_text": output_text
        }

        if args.debug:
            record["prompt_used"] = prompt

        append_jsonl(outputs_path, record)

    print(f"Done. Results saved to {outputs_path}")

if __name__ == "__main__":
    main()
