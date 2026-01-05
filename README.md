# LLM Evaluation Tool

A simple evaluation tool to compare how different prompt versions affect LLM outputs, while keeping the model and dataset fixed.

The project focuses on prompt iteration and provides a structured way to tell whether a prompt change actually improves the results.

---


## Problem Framing

Prompt changes are one of the fastest ways to improve LLM behavior, but they’re often evaluated informally.

So in this project
- The model stays the same.
- The dataset stays the same.
- The only thing that changes is the prompt.

All outputs are then evaluated using the same, consistent rules.

The task I used here is rewriting customer support responses, because it naturally exposes common LLM failure modes things like hallucinations, missing required facts, and tone drift.


---

## Approach

At a high level, the workflow looks like this:

1. A dataset defines:
   - allowed context (ground truth facts)
   - a low quality draft response
   - facts that must be preserved
   - facts that must not be invented

2. For each test case:
   - the prompt is constructed using the dataset fields
   - the model rewrites the draft response
   - outputs are saved per run and don’t get overwritten

3. Outputs are evaluated using:
   - deterministic, rule based checks (primary signal)
   - an optional LLM judge (secondary signal)

4. Results from two prompt versions are compared.

---

## Evaluation approach

### Generation
The generation step captures the model’s raw behavior.

For each test case, the model rewrites the provided draft response using the specified prompt.
The generated output is saved to `outputs.jsonl` nside a new run folder.

No evaluation or scoring happens at this stage.


### Deterministic evaluation (primary)
Each output is checked against expectations defined in the dataset:
- required facts must be present
- forbidden phrases or patterns must not appear
- simple structural constraints are verified

These checks are explicit and reproducible, and form the main evaluation signal.

### LLM judge (secondary)
An optional judge model provides qualitative signals such as:
- tone quality
- meaning preservation
- whether new facts appear to be introduced

The judge helps with qualitative judgment but doesn’t replace the deterministic checks.

### Comparison
Evaluation results from prompt v1 and v2 are compared overall and by category to understand where a prompt helps or regresses.

---

## Repository structure

```
llm_project/
├── data/
│   └── test_cases.jsonl      # Evaluation dataset
├── prompts/
│   ├── v1.txt                # Prompt version 1
│   ├── v2.txt                # Prompt version 2
│   └── judge.txt             # Judge prompt
├── src/
│   ├── generate.py           # Generate model outputs
│   ├── evaluate.py           # Evaluate outputs
│   ├── compare.py            # Compare v1 vs v2 results
│   └── utils.py              # Shared helpers
├── runs/                     # Saved outputs and scores per run
├── requirements.txt
├── .env                      # API keys 
└── README.md
```

Each run is stored in its own folder so results aren’t overwritten.

---

## How to run

### Setup
```bash
python -m venv .venv
source .venv/bin/activate    # Mac/Linux
# .venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

Create a `.env` file in the project root:
```env
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-4o-mini
OPENAI_JUDGE_MODEL=gpt-4o-mini
```

### Generate outputs
```bash
python -m src.generate --dataset data/test_cases.jsonl --prompt prompts/v1.txt --version v1
python -m src.generate --dataset data/test_cases.jsonl --prompt prompts/v2.txt --version v2
```

### Evaluate a run
```bash
python -m src.evaluate \
  --dataset data/test_cases.jsonl \
  --outputs runs/<RUN_ID>/outputs.jsonl \
  --judge \
  --judge_prompt prompts/judge.txt
```
Run this once for the v1 run and once for the v2 run.

### Compare prompt versions
```bash
python -m src.compare \
  --v1_scores runs/<V1_RUN_ID>/scores.jsonl \
  --v2_scores runs/<V2_RUN_ID>/scores.jsonl
```

---

## Assumptions and limitations

**Assumptions**
- The dataset accurately encodes what “correct” behavior looks like.
- For rewriting tasks, fact preservation and hallucination avoidance matter more than wording similarity.
- Deterministic checks provide the most reliable signal.

**Limitations**
- Subtle semantic errors can be missed by rules.
- LLM judges can be inconsistent.
- Results are specific to this dataset and model.
- Scores should be interpreted comparatively, not as absolute quality.

---
