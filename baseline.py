# baseline.py: the naive version. Sends the WHOLE knowledge base every time.
import glob
import hashlib
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

RETRY_DELAYS_S = (5, 10, 20)
REQUIRED_RESULT_KEYS = {
    "question",
    "answer",
    "input_tokens",
    "output_tokens",
    "latency_s",
}


def load_kb():
    text = ""
    for path in sorted(glob.glob("kb/*")):
        with open(path, encoding="utf-8") as f:
            text += f.read() + "\n"
    return text


SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew
coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you
are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}
"""


def _is_retryable_503(exc: Exception) -> bool:
    """Return True only for temporary HTTP 503 / UNAVAILABLE errors."""
    code = getattr(exc, "code", None)
    if code is not None:
        return code == 503
    msg = str(exc).upper()
    return "503" in msg and "UNAVAILABLE" in msg


def call_llm(system, user):
    """Call Gemini with the full system prompt and user question.

    Retries temporary 503 UNAVAILABLE errors with bounded exponential backoff
    (delays of 5, 10, 20 seconds; max 3 retries after the initial attempt).
    Returns (answer_text, input_tokens, output_tokens) using actual API
    usage_metadata: prompt_token_count for input_tokens, and
    candidates_token_count + thoughts_token_count (treating absent/None
    thoughts_token_count as 0) for billable output_tokens.
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set in the environment.")
    if not model:
        raise RuntimeError("GEMINI_MODEL is not set in the environment.")

    client = genai.Client(api_key=api_key)

    max_attempts = 1 + len(RETRY_DELAYS_S)
    response = None
    for attempt in range(max_attempts):
        try:
            response = client.models.generate_content(
                model=model,
                contents=user,
                config=types.GenerateContentConfig(system_instruction=system),
            )
            break
        except Exception as exc:
            if _is_retryable_503(exc) and attempt < len(RETRY_DELAYS_S):
                time.sleep(RETRY_DELAYS_S[attempt])
                continue
            sanitized = str(exc).replace(api_key, "[REDACTED]")
            raise RuntimeError(
                f"Gemini API request failed ({type(exc).__name__}): {sanitized}"
            ) from None

    answer_text = response.text
    if answer_text is None:
        raise RuntimeError("Gemini API response did not include text output.")

    usage = getattr(response, "usage_metadata", None)
    if usage is None:
        raise RuntimeError("Gemini API response is missing usage_metadata.")

    input_tokens = getattr(usage, "prompt_token_count", None)
    candidates_tokens = getattr(usage, "candidates_token_count", None)
    if input_tokens is None or candidates_tokens is None:
        raise RuntimeError(
            "Gemini API usage_metadata is missing prompt_token_count or candidates_token_count."
        )

    thoughts_tokens = getattr(usage, "thoughts_token_count", None)
    output_tokens = candidates_tokens + (0 if thoughts_tokens is None else thoughts_tokens)

    return answer_text, input_tokens, output_tokens


def answer(question):
    kb = load_kb()
    start = time.time()
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
    return {
        "question": question,
        "answer": text,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "latency_s": round(time.time() - start, 2),
    }


def _load_valid_partial(partial_path: Path, model: str, kb_hash: str, questions: list[str]) -> list[dict]:
    """Load partial results if they exist and match the current benchmark config."""
    if not partial_path.exists():
        return []
    try:
        data = json.loads(partial_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []

    if not isinstance(data, dict):
        return []
    if (
        data.get("model") != model
        or data.get("kb_hash") != kb_hash
        or data.get("questions") != questions
    ):
        return []

    saved_results = data.get("results")
    if not isinstance(saved_results, list) or len(saved_results) > len(questions):
        return []

    for idx, item in enumerate(saved_results):
        if not isinstance(item, dict) or set(item.keys()) != REQUIRED_RESULT_KEYS:
            return []
        if item.get("question") != questions[idx]:
            return []

    return list(saved_results)


def run_benchmark(
    questions_path: str = "eval/questions.txt",
    output_path: str = "results_baseline.json",
    partial_path: str = "results_baseline.partial.json",
) -> list[dict]:
    """Run the baseline benchmark with incremental checkpointing and resume."""
    with open(questions_path, encoding="utf-8") as f:
        questions = [q.strip() for q in f if q.strip()]

    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    kb_hash = hashlib.sha256(load_kb().encode("utf-8")).hexdigest()
    partial_file = Path(partial_path)

    results = _load_valid_partial(partial_file, model, kb_hash, questions)
    for question in questions[len(results) :]:
        results.append(answer(question))
        checkpoint = {
            "model": model,
            "kb_hash": kb_hash,
            "questions": questions,
            "results": results,
        }
        partial_file.write_text(
            json.dumps(checkpoint, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    return results


if __name__ == "__main__":
    results = run_benchmark()
    print("done:", len(results), "questions")
