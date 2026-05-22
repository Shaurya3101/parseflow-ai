import json
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

_api_key = os.getenv("GEMINI_API_KEY")
if not _api_key:
    raise RuntimeError(
        "GEMINI_API_KEY is missing. Add it to your .env file (see .env.example)."
    )

client = genai.Client(api_key=_api_key)

# Free tier: gemini-2.0-flash often has limit 0. Override in .env if needed.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


def _parse_json_response(raw_text: str) -> dict:
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(lines[1:-1]).strip()
    return json.loads(text)


def extract_document(file_bytes: bytes, mime_type: str) -> dict:
    """
    Send a document to Gemini and extract structured data from it.
    Returns a dict that maps directly to our Job model fields.
    """
    prompt = """
    You are a document intelligence expert. Analyze this document carefully.

    Return a JSON object with exactly these fields:
    {
        "document_type": "invoice|contract|passport|bank_statement|receipt|id_card|other",
        "confidence": 0.95,
        "page_count": 1,
        "extracted_fields": {
            "field_name": "field_value"
        }
    }

    Rules:
    - confidence is a float between 0.0 and 1.0
    - Extract ALL important fields you can find
    - Use snake_case for field names
    - Return ONLY the JSON object, no explanation, no markdown, no code blocks
    """

    start_time = time.time()

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=[
            types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
            prompt,
        ],
    )

    elapsed_ms = int((time.time() - start_time) * 1000)

    raw_text = response.text
    if not raw_text:
        raise ValueError("Gemini returned an empty response.")

    result = _parse_json_response(raw_text)
    result["processing_time_ms"] = elapsed_ms
    return result
