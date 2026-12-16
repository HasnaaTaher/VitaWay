

import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai

from hospital.hospital_database import (
    load_hospitals,
    get_supported_specialties,
)

# ==============================
# Project configuration
# ==============================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROMPT_PATH = PROJECT_ROOT / "chatbot" / "prompts" / "specialty_prompt.txt"

load_dotenv(PROJECT_ROOT / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = "gemini-3.5-flash-lite"

# If the main model is overloaded, try these models in order.
# (Use model names that are available on YOUR API key.)
FALLBACK_MODELS = ["gemini-2.5-flash", "gemini-2.5-flash-lite"]

MAX_RETRIES = 3          # attempts per model
RETRY_BASE_DELAY = 1.5   # seconds (1.5 -> 3 -> 6 ...)
RETRYABLE_CODES = {429, 500, 503, 504}

# ==============================
# Hospital specialties
# ==============================

hospitals = load_hospitals()
SPECIALTIES = get_supported_specialties(hospitals)

# ==============================
# Gemini client
# ==============================

client = genai.Client(api_key=API_KEY) if API_KEY else None


# ==============================
# Fallback response
# ==============================

def manual_fallback(reason="Please select a specialty manually."):
    return {
        "status": "manual_selection",
        "question": None,
        "specialty": None,
        "reason": reason
    }


def retryable_fallback(reason):
    """A temporary AI failure: the patient may try again."""
    result = manual_fallback(reason)
    result["retryable"] = True
    return result


# ==============================
# Load system prompt
# ==============================

def load_system_prompt():
    """Read chatbot instructions."""

    if not PROMPT_PATH.exists():
        raise FileNotFoundError(
            f"Prompt file not found: {PROMPT_PATH}"
        )

    return PROMPT_PATH.read_text(encoding="utf-8")


# ==============================
# Validate Gemini response
# ==============================

def validate_response(result):
    """Validate Gemini output before using it."""

    allowed_statuses = {
        "question",
        "recommendation",
        "emergency",
        "manual_selection"
    }

    if not isinstance(result, dict):
        return manual_fallback("Invalid AI response.")

    status = result.get("status")

    if status not in allowed_statuses:
        return manual_fallback("Unsupported AI response.")

    specialty = result.get("specialty")
    question = result.get("question")
    reason = result.get("reason")

    if reason is not None and not isinstance(reason, str):
        reason = None

    if status == "recommendation":

        if not isinstance(specialty, str):
            return manual_fallback("Invalid specialty.")

        specialty = specialty.strip().lower().replace(" ", "_")

        if specialty not in SPECIALTIES:
            unsupported = manual_fallback(
                "The suggested specialty is not supported."
            )
            unsupported["ai_unclear"] = True
            return unsupported

        return {
            "status": "recommendation",
            "question": None,
            "specialty": specialty,
            "reason": reason
        }

    if status == "question":

        if not isinstance(question, str) or not question.strip():
            return manual_fallback("Invalid clarification question.")

        return {
            "status": "question",
            "question": question.strip(),
            "specialty": None,
            "reason": reason
        }

    if status == "emergency":
        return {
            "status": "emergency",
            "question": None,
            "specialty": None,
            "reason": reason
        }

    # The AI answered but could not decide (different from an API failure)
    unclear = manual_fallback(
        reason or "Manual specialty selection is required."
    )
    unclear["ai_unclear"] = True
    return unclear


# ==============================
# Retry helper (handles 503 / 429)
# ==============================

def _is_retryable(error):
    code = getattr(error, "code", None) or getattr(error, "status_code", None)
    return code in RETRYABLE_CODES


def generate_with_retry(prompt):
    """
    Call Gemini with retries + exponential backoff.
    If the main model keeps failing, try the fallback models.
    """

    last_error = None

    for model in [MODEL_NAME] + FALLBACK_MODELS:

        for attempt in range(MAX_RETRIES):

            try:
                return client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config={"response_mime_type": "application/json"},
                )

            except Exception as error:
                last_error = error

                if not _is_retryable(error):
                    if getattr(error, "code", None) == 404:
                        break  # model not found -> try next model
                    raise

                delay = RETRY_BASE_DELAY * (2 ** attempt)
                print(
                    f"[Gemini] {model} busy "
                    f"(attempt {attempt + 1}/{MAX_RETRIES}), "
                    f"retrying in {delay:.1f}s..."
                )
                time.sleep(delay)

    raise last_error


# ==============================
# Main Gemini integration
# ==============================

def get_llm_response(patient_complaint, conversation_history=None,
                     no_question_limit=False):
    """
    Send patient complaint to Gemini.

    Return a validated response.
    Use manual selection if the AI service fails.
    """

    if not isinstance(patient_complaint, str) or not patient_complaint.strip():
        return manual_fallback("Patient complaint is empty.")

    if not client:
        return manual_fallback(
            "Gemini API key is unavailable."
        )

    try:

        system_prompt = load_system_prompt()

        prompt = f"""
{system_prompt}

AVAILABLE SPECIALTIES:
{json.dumps(SPECIALTIES, ensure_ascii=False)}

CONVERSATION HISTORY:
{json.dumps(conversation_history or [], ensure_ascii=False)}

PATIENT COMPLAINT:
{patient_complaint}

IMPORTANT:
- Return JSON only.
- Use only the available specialties.
- Ask a clarification question if more information is needed.
- Never invent a specialty.
- Write "question" and "reason" in the patient's language. If the patient
  writes in Arabic, reply in simple Egyptian Arabic.
"""

        if no_question_limit:
            prompt += (
                "\nThe 3-question limit (rules 5 and 10) no longer applies. "
                "Keep asking ONE new question at a time until you can "
                "recommend a specialty. Do not return manual_selection "
                "only because the complaint is still unclear. "
                "Emergency rules still apply.\n"
            )

        response = generate_with_retry(prompt)

        if not response or not response.text:
            return retryable_fallback("Gemini returned an empty response.")

        result = json.loads(response.text)

        return validate_response(result)

    except json.JSONDecodeError:
        return retryable_fallback("Gemini returned invalid JSON.")

    except Exception as e:
        print("\n========== GEMINI ERROR ==========")
        print(type(e).__name__)
        print(str(e))
        print("==================================\n")

        return retryable_fallback(
            "Gemini API is currently unavailable."
        )


# ==============================
# Local testing
# ==============================

if __name__ == "__main__":

    print("Supported specialties:")

    for specialty in SPECIALTIES:
        print("-", specialty)

    print("\nTotal specialties:", len(SPECIALTIES))

    print("\nAPI configuration:")

    if client:
        print("Gemini API key loaded.")
    else:
        print("Gemini API key not found. Manual fallback enabled.")

    print("\nLLM integration module loaded successfully.")

