import json
from typing import List, Optional, Tuple

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field

# schema the judge model to return and scoring on 1 - 5
class JudgeResult(BaseModel):
    tone: int = Field(ge=1, le=5) 
    meaning_preserved: int = Field(ge=1, le=5)
    new_facts: bool
    missing_must_keep: List[str] = Field(default_factory=list)
    forbidden_claims: List[str] = Field(default_factory=list)
    reason: str

# load the key 
def get_client() -> OpenAI:
    load_dotenv(dotenv_path=".env")
    return OpenAI()


def run_judge(
    client: OpenAI,
    model: str,
    prompt: str,
    temperature: float = 0.0,
    max_output_tokens: int = 300):
    
    try:
        resp = client.responses.parse(
            model=model,
            input=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            text_format=JudgeResult,
        )
        return resp.output_parsed, None

    except AttributeError:
        resp = client.responses.create(
            model=model,
            input=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )
        txt = (resp.output_text or "").strip()
        start = txt.find("{")
        end = txt.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return None, f"Judge did not return JSON. Got: {txt[:200]}"
        data = json.loads(txt[start : end + 1])
        return JudgeResult.model_validate(data), None

    except Exception as e:
        return None, str(e)
