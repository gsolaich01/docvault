import json
import logging
from google import genai
from google.genai import types
from app.core.config import settings

logger = logging.getLogger(__name__)

OCR_PROMPT = """You are an expert document parser. Analyze this document image carefully.

First identify the document type, then extract ALL relevant fields specific to that type.

Return ONLY valid JSON in this exact structure:

{
  "document_type": "Invoice | Warranty | Insurance | License | Bill | Property | Medical | Vehicle | Passport | Other",
  "document_name": "descriptive name e.g. 'Tax Invoice - Dwarikesh Sugar Industries'",
  "expiry_date": "YYYY-MM-DD or null",
  "confidence": "high | medium | low",

  "fields": {
    // For Invoice / Bill:
    // "invoice_number": "INV/FY2026/004",
    // "invoice_date": "2026-01-19",
    // "due_date": "YYYY-MM-DD or null",
    // "seller_name": "Gurpreet Singh",
    // "seller_address": "Mohali, Punjab, India",
    // "seller_gstin": "GSTIN number or null",
    // "buyer_name": "Dwarikesh Sugar Industries Ltd.",
    // "buyer_address": "Dwarikesh Nagar, District Bijnor - 246763",
    // "buyer_gstin": "GSTIN or null",
    // "place_of_supply": "Uttar Pradesh",
    // "items": [
    //   { "sr": 1, "description": "IT Consulting - Prabhasakshi APP Module", "qty": 1, "rate": 24800, "amount": 42800 }
    // ],
    // "subtotal": 42800,
    // "tax_amount": null,
    // "total_amount": 42800,
    // "amount_in_words": "Indian Rupees Forty Two Thousand...",
    // "payment_terms": null,
    // "notes": "Consultant: Gurpreet Singh"

    // For Warranty:
    // "product_name", "model_number", "serial_number", "purchase_date", "warranty_period", "seller_name"

    // For Insurance:
    // "policy_number", "insurer", "insured_name", "sum_insured", "premium", "start_date", "end_date", "type"

    // For Medical:
    // "patient_name", "doctor_name", "hospital", "diagnosis", "medicines", "date", "amount"

    // For Vehicle:
    // "vehicle_number", "make_model", "owner_name", "rc_date", "insurance_expiry", "fitness_expiry", "tax_paid_till"

    // For Property:
    // "property_address", "owner_name", "area", "registration_number", "registered_on", "market_value"

    // For Passport / License:
    // "full_name", "dob", "issue_date", "expiry_date", "number", "issued_by", "nationality"

    // Extract ALL fields that are visible. Use null for missing fields.
    // For items/medicines/etc use arrays.
  },

  "notes": "any other important details not captured above or null"
}

IMPORTANT:
- Extract EVERY visible field, do not skip any.
- Items must be an array, not a string.
- Dates must be YYYY-MM-DD format.
- Amounts must be numbers, not strings.
- Do not hallucinate — only extract what is clearly visible."""


async def extract_document_fields(file_bytes: bytes, mime_type: str) -> tuple[dict, int, int]:
    """Returns (extracted_fields, input_tokens, output_tokens)"""
    client = genai.Client(api_key=settings.google_api_key)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            OCR_PROMPT,
            types.Part.from_bytes(
                data=file_bytes,
                mime_type=mime_type if mime_type != "application/pdf" else "image/jpeg"
            )
        ],
        config=types.GenerateContentConfig(
            temperature=0.1,
            response_mime_type="application/json"
        )
    )

    # Capture token usage
    input_tokens  = 0
    output_tokens = 0
    if hasattr(response, "usage_metadata") and response.usage_metadata:
        input_tokens  = response.usage_metadata.prompt_token_count or 0
        output_tokens = response.usage_metadata.candidates_token_count or 0

    return json.loads(response.text), input_tokens, output_tokens
