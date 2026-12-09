import sys
import os
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

from app.services import ai_service

try:
    vec = ai_service.embed_text("Food safety regulations")
    print(f"Embedding success! Length: {len(vec)}, first 3: {vec[:3]}")
except Exception as e:
    print("Embedding failed:", type(e), e)
