# baseline.py: the naive version. Sends the WHOLE knowledge base every time.
import glob
import json
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()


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


def call_llm(system, user):
    """Call Gemini with the full system prompt and user question.

    Returns (answer_text, input_tokens, output_tokens) using actual API
    usage_metadata (prompt_token_count and candidates_token_count).
    Note: Gemini reports thoughts_token_count separately when thinking is used,
    and thinking tokens are billed at the output token rate.
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set in the environment.")
    if not model:
        raise RuntimeError("GEMINI_MODEL is not set in the environment.")

    client = genai.Client(api_key=api_key)

    try:
        response = client.models.generate_content(
            model=model,
            contents=user,
            config=types.GenerateContentConfig(system_instruction=system),
        )
    except Exception as exc:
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
    output_tokens = getattr(usage, "candidates_token_count", None)
    if input_tokens is None or output_tokens is None:
        raise RuntimeError(
            "Gemini API usage_metadata is missing prompt_token_count or candidates_token_count."
        )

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


if __name__ == "__main__":
    with open("eval/questions.txt", encoding="utf-8") as f:
        questions = [q.strip() for q in f if q.strip()]
    results = [answer(q) for q in questions]
    with open("results_baseline.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")
