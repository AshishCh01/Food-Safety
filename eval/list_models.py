import sys
import os
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

from app.core.gemini import get_gemini_client

client = get_gemini_client()
try:
    models = list(client.models.list())
    print("Found models:", [m.name for m in models][:20])
except Exception as e:
    print("List failed:", e)
