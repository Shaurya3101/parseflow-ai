# ai_service.py
# ─────────────────────────────────────────────────────────────────────────────
# This file is the AI brain of ParseFlow AI.
# It takes raw file bytes, sends them to Google Gemini,
# and returns structured extracted data as a Python dict.
# ─────────────────────────────────────────────────────────────────────────────

import os
import base64
import json
import time

import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

# ── Configure Gemini ──────────────────────────────────────────────────────────
# genai.configure() sets up the API key globally.
# After this line, every Gemini call uses this key automatically.
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# gemini-1.5-flash is fast and free — perfect for document extraction.
# It can read PDFs, images, and text natively.
model = genai.GenerativeModel("gemini-1.5-flash")


# ── Main Extraction Function ──────────────────────────────────────────────────
# This is the only function jobs.py needs to call.
# Input:  raw file bytes + MIME type (e.g. "application/pdf")
# Output: dict with document_type, confidence, extracted_fields, page_count
def extract_document(file_bytes: bytes, mime_type: str) -> dict:
    """
    Send a document to Gemini and extract structured data from it.
    Returns a dict that maps directly to our Job model fields.
    """

    # ── Step 1: Build the prompt ───────────────────────────────────────────
    # We tell Gemini exactly what we want back.
    # Asking for JSON output makes parsing the response easy and reliable.
    prompt = """
    You are a document intelligence expert. Analyze this document carefully.

    Return a JSON object with exactly these fields:
    {
        "document_type": "invoice|contract|passport|bank_statement|receipt|id_card|other",
        "confidence": 0.95,
        "page_count": 1,
        "extracted_fields": {
            // All important fields you find in the document
            // For invoice: vendor_name, invoice_number, total_amount, due_date, line_items
            // For passport: full_name, passport_number, nationality, date_of_birth, expiry_date
            // For contract: parties, effective_date, termination_date, key_terms
            // For receipt: merchant_name, total_amount, date, items
            // For any other type: extract whatever fields are most important
        }
    }

    Rules:
    - confidence is a float between 0.0 and 1.0 (how confident you are in the extraction)
    - Extract ALL important fields you can find
    - Use snake_case for field names
    - Return ONLY the JSON object, no explanation, no markdown, no code blocks
    """

    # ── Step 2: Encode file as base64 ─────────────────────────────────────
    # Gemini accepts files as base64-encoded strings.
    # base64 converts raw bytes into a safe text format for transmission.
    # Example: b'\x89PNG' becomes 'iVBORw0KGgo='
    encoded_file = base64.b64encode(file_bytes).decode("utf-8")

    # ── Step 3: Record start time ─────────────────────────────────────────
    # We measure how long Gemini takes to respond.
    # This gets stored in processing_time_ms in the database.
    start_time = time.time()

    # ── Step 4: Call Gemini API ───────────────────────────────────────────
    # We send two things to Gemini:
    #   1. The actual document (as base64 encoded bytes)
    #   2. Our instructions (the prompt above)
    response = model.generate_content([
        {
            "mime_type": mime_type,
            "data": encoded_file
        },
        prompt
    ])

    # ── Step 5: Calculate processing time ────────────────────────────────
    elapsed_ms = int((time.time() - start_time) * 1000)

    # ── Step 6: Parse Gemini's response ──────────────────────────────────
    # Gemini returns plain text. We told it to return JSON,
    # so we parse the text into a Python dict.
    raw_text = response.text.strip()

    # Sometimes Gemini wraps JSON in markdown code blocks like ```json ... ```
    # This cleans that up just in case.
    if raw_text.startswith("```"):
        lines = raw_text.split("\n")
        raw_text = "\n".join(lines[1:-1])

    result = json.loads(raw_text)

    # ── Step 7: Add processing time and return ────────────────────────────
    result["processing_time_ms"] = elapsed_ms

    return result