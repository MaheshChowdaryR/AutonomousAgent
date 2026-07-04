import os
import json
import re
import time
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY not set in .env")

genai.configure(api_key=API_KEY)
_model = genai.GenerativeModel(MODEL_NAME)

# Throttle tracking to stay within free-tier rate limits (e.g. 5 req/min)
_last_call_time = 0.0
_MIN_SECONDS_BETWEEN_CALLS = 17.0  # ~4-5 calls per minute, safely under quota


def call_gemini(prompt: str, retries: int = 2, backoff: float = 1.5) -> str:
    """
    Calls Gemini with simple retry & fallback logic.
    Throttles calls to stay within free-tier rate limits.
    Raises RuntimeError if all attempts fail.
    """
    global _last_call_time
    last_error = None
    for attempt in range(retries + 1):
        try:
            elapsed = time.time() - _last_call_time
            if elapsed < _MIN_SECONDS_BETWEEN_CALLS:
                time.sleep(_MIN_SECONDS_BETWEEN_CALLS - elapsed)

            response = _model.generate_content(prompt)
            _last_call_time = time.time()

            text = response.text
            if not text or not text.strip():
                raise ValueError("Empty response from Gemini")
            return text
        except Exception as e:
            last_error = e
            if attempt < retries:
                time.sleep(backoff * (attempt + 1))
                continue
    raise RuntimeError(f"Gemini call failed after {retries + 1} attempts: {last_error}")


def extract_json(raw_text: str):
    """
    Defensively extracts JSON from a Gemini response that may be wrapped
    in markdown code fences or have leading/trailing commentary.
    """
    text = raw_text.strip()

    # Strip markdown code fences like ```json ... ``` or ``` ... ```
    fence_match = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1).strip()

    # If there's still leading/trailing junk, try to isolate the outermost
    # JSON array or object.
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    array_match = re.search(r"(\[.*\])", text, re.DOTALL)
    if array_match:
        try:
            return json.loads(array_match.group(1))
        except json.JSONDecodeError:
            pass

    obj_match = re.search(r"(\{.*\})", text, re.DOTALL)
    if obj_match:
        try:
            return json.loads(obj_match.group(1))
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Could not parse JSON from Gemini response: {raw_text[:300]}")


def call_gemini_json(prompt: str, strict_retry_suffix: str = "\n\nReturn ONLY valid JSON. No markdown, no commentary, no code fences."):
    """
    Calls Gemini expecting a JSON response. If parsing fails on the first
    attempt, retries once with a stricter instruction appended.
    """
    raw = call_gemini(prompt)
    try:
        return extract_json(raw)
    except ValueError:
        raw_retry = call_gemini(prompt + strict_retry_suffix)
        return extract_json(raw_retry)