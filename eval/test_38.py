import sys
import os
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

from app.core.gemini import get_gemini_client

client = get_gemini_client()
for m in ["gemini-3.8-flash", "gemini-3.6-flash"]:
    try:
        res = client.models.generate_content(model=m, contents="Say 'ok'")
        print(f"Gemini {m}: SUCCESS -> {res.text.strip()}")
    except Exception as e:
        print(f"Gemini {m}: FAILED -> {e}")
