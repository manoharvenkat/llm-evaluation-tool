# LLM Evaluation Tool — Task Description

We use large language models for internal workflows such as summarization, rewriting, and support response generation.

As these systems evolve, we need better ways to evaluate output quality and detect regressions when prompts or models change.

## Task

Design and implement a small evaluation tool that helps assess the quality of LLM-generated outputs on real tasks. The goal is not UI polish, but engineering clarity and evaluation thinking.

## Requirements

### 1. Inputs
- A small dataset of inputs
- A prompt template
- One or more LLMs

The dataset can be synthetic but should reflect a real use case.

### 2. LLM Output Generation
- Generate outputs for each input using the selected model(s)
- Keep the implementation simple and reproducible

### 3. Evaluation
- Implement at least one automated scoring method
- Explain why the method was chosen

### 4. Results
Provide a clear way to inspect:
- Model outputs
- Evaluation scores or judgments
- Differences between models or prompt versions

## Deliverables
- Source code
- README explaining problem framing, evaluation approach, assumptions, and limitations

## Constraints
- Keep the scope small
- Use any language or framework
- Focus on clarity and reasoning
