import sys
import os
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

from app.core.config import get_settings
from app.services import ai_service

settings = get_settings()
print(f"Main model: {settings.gemini_main_model}")
print(f"Reasoning model: {settings.gemini_reasoning_model}")
print(f"Fallback model: {settings.groq_fallback_model}")

try:
    resp = ai_service.generate_text("Return the word OK")
    print("Gemini response:", resp.strip())
except Exception as e:
    print("Gemini call failed:", type(e), e)
    if settings.groq_api_key.get_secret_value():
        try:
            print("Trying Groq fallback...")
            groq_resp = ai_service.generate_text_groq("Return the word OK") if hasattr(ai_service, 'generate_text_groq') else "No direct generate_text_groq"
            print("Groq response:", groq_resp)
        except Exception as ge:
            print("Groq failed:", type(ge), ge)
