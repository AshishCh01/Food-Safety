import sys
import os
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

from app.core.config import get_settings
from app.core.gemini import get_gemini_client
from google.genai import types

settings = get_settings()
client = get_gemini_client()
print("Key length:", len(settings.gemini_api_key.get_secret_value()))
print("Model:", settings.gemini_main_model)

try:
    resp = client.models.generate_content(
        model=settings.gemini_main_model,
        contents="Say hello",
    )
    print("Success:", resp.text)
except Exception as e:
    print("Direct call failed:", type(e), e)

from app.services import ai_service
try:
    print("Testing Groq fallback...")
    res = ai_service.generate_structured_json_groq('{"test": true} Respond with JSON {"status": "ok"}')
    print("Groq result:", res)
except Exception as ge:
    print("Groq failed:", type(ge), ge)
