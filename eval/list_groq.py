import sys
import os
import httpx
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

from app.core.config import get_settings

settings = get_settings()
groq_key = settings.groq_api_key.get_secret_value()

r = httpx.get("https://api.groq.com/openai/v1/models", headers={"Authorization": f"Bearer {groq_key}"})
if r.status_code == 200:
    for m in r.json().get("data", []):
        print("Model ID:", m["id"])
else:
    print("Failed:", r.status_code)
