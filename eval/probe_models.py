import sys
import os
import httpx
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

from app.core.config import get_settings
from app.core.gemini import get_gemini_client

settings = get_settings()
groq_key = settings.groq_api_key.get_secret_value()

print("Checking Groq available models...")
if groq_key:
    r = httpx.get("https://api.groq.com/openai/v1/models", headers={"Authorization": f"Bearer {groq_key}"})
    if r.status_code == 200:
        model_ids = [m["id"] for m in r.json().get("data", [])]
        print("Available Groq models:", [m for m in model_ids if "llama" in m or "qwen" in m or "gemma" in m][:10])
    else:
        print("Groq models endpoint failed:", r.status_code, r.text)

print("\nRetrying Gemini...")
client = get_gemini_client()
for m in [settings.gemini_main_model, "gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]:
    try:
        res = client.models.generate_content(model=m, contents="Say 'ok'")
        print(f"Gemini {m}: SUCCESS -> {res.text.strip()}")
        break
    except Exception as e:
        print(f"Gemini {m}: FAILED -> {e}")
