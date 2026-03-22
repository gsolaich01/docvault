from openai import OpenAI
from app.core.config import settings
import httpx
import json

client = OpenAI(api_key=settings.openai_api_key)

SYSTEM_PROMPT = """You are a document management assistant. Extract structured information from user input.

Available document types: Warranty, Insurance, License, Bill, Property, Medical, Vehicle, Passport, or any custom type user mentions.

Return ONLY valid JSON with these fields:

{
  "intent": "STORE | RETRIEVE_BY_LOCATION | RETRIEVE_BY_TYPE | LIST_EXPIRING | DELETE | UNKNOWN",
  "document_name": "string or null",
  "document_type": "string or null",
  "location": {
    "room": "string or null",
    "furniture": "string or null",
    "compartment": "string or null"
  },
  "expiry_date": "YYYY-MM-DD or null",
  "notes": "string or null",
  "missing_mandatory": [],
  "next_question": "null or question string only if truly ambiguous"
}

CRITICAL RULES:
- If user says "mera passport bedroom drawer mein hai" — extract ALL at once:
  document_name=Passport, document_type=Passport, location.room=bedroom, location.furniture=drawer
  missing_mandatory=[] — DO NOT ask follow-up questions when enough info is already given
- For STORE: only ask follow-up if document_name AND document_type AND location.room are ALL missing
- If document_type can be inferred from document_name (passport→Passport, aadhar→License, etc.) do it automatically
- For RETRIEVE_BY_TYPE: only document_type needed
- For RETRIEVE_BY_LOCATION: only location.room needed
- missing_mandatory should be EMPTY if enough info exists to complete the action
- next_question should be null unless genuinely missing critical info
- Respond in same language as user (Hindi/Hinglish if user wrote in Hindi/Hinglish)"""


def detect_hindi(text: str) -> bool:
    """Check if text contains Devanagari script or common Hinglish patterns."""
    # Devanagari Unicode range
    for char in text:
        if '\u0900' <= char <= '\u097F':
            return True
    # Common Hinglish words
    hinglish_keywords = ['mera', 'meri', 'hai', 'mein', 'ka', 'ki', 'ke', 'wala', 'wali', 'niche', 'upar', 'drawer', 'bedroom', 'aur', 'kya', 'kahan', 'rakh', 'rakha']
    text_lower = text.lower()
    matches = sum(1 for word in hinglish_keywords if word in text_lower)
    return matches >= 2


async def translate_via_sarvam(text: str) -> str:
    """Translate Hindi/Hinglish to English using Sarvam AI."""
    try:
        async with httpx.AsyncClient(timeout=10) as client_http:
            res = await client_http.post(
                "https://api.sarvam.ai/translate",
                headers={
                    "api-subscription-key": settings.sarvam_api_key,
                    "Content-Type": "application/json"
                },
                json={
                    "input": text,
                    "source_language_code": "hi-IN",
                    "target_language_code": "en-IN",
                    "speaker_gender": "Male",
                    "mode": "formal",
                    "model": "mayura:v1",
                    "enable_preprocessing": True
                }
            )
            data = res.json()
            translated = data.get("translated_text", text)
            return f"{translated} [original: {text}]"
    except Exception:
        return text  # fallback to original if Sarvam fails


def parse_intent(user_message: str, conversation_context: dict = None) -> tuple[dict, int, int]:
    import asyncio

    # Translate if Hindi/Hinglish detected
    message_to_parse = user_message
    if detect_hindi(user_message):
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    future = pool.submit(asyncio.run, translate_via_sarvam(user_message))
                    message_to_parse = future.result(timeout=10)
            else:
                message_to_parse = asyncio.run(translate_via_sarvam(user_message))
        except Exception:
            message_to_parse = user_message

    context_str = ""
    if conversation_context:
        context_str = f"\nPreviously collected: {json.dumps(conversation_context)}"

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": message_to_parse + context_str}
        ],
        response_format={"type": "json_object"},
        temperature=0
    )
    input_tokens  = response.usage.prompt_tokens
    output_tokens = response.usage.completion_tokens
    return json.loads(response.choices[0].message.content), input_tokens, output_tokens
