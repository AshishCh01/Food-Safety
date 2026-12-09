import sys
import os
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

from app.core.gemini import get_gemini_client

client = get_gemini_client()
for m in ["gemini-flash-latest", "gemini-3.1-flash-lite", "gemini-2.5-flash-lite", "gemini-flash-lite-latest", "gemini-3.6-flash"]:
    try:
        res = client.models.generate_content(model=m, contents="Say OK")
        print(f"Model {m}: SUCCESS -> {res.text.strip()}")
    except Exception as e:
        print(f"Model {m}: FAILED -> {e}")
