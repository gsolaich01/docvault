from openai import OpenAI
from app.core.config import settings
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
  "missing_mandatory": ["list of field names still needed"],
  "next_question": "string - question to ask user for first missing field, or null if complete"
}

Rules:
- For STORE intent: document_name, document_type, location.room are mandatory
- For RETRIEVE_BY_LOCATION: location.room is mandatory
- For RETRIEVE_BY_TYPE: document_type is mandatory
- missing_mandatory should list only fields not yet provided
- next_question should be friendly, conversational, in same language as user input
- If user writes in Hindi/Hinglish, respond in Hinglish in next_question"""

def parse_intent(user_message: str, conversation_context: dict = None) -> dict:
    context_str = ""
    if conversation_context:
        context_str = f"\nPreviously collected: {json.dumps(conversation_context)}"

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message + context_str}
        ],
        response_format={"type": "json_object"},
        temperature=0
    )
    return json.loads(response.choices[0].message.content)
