import sys
import os
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

os.environ["GROQ_FALLBACK_MODEL"] = "openai/gpt-oss-20b"
from app.core.config import get_settings
get_settings.cache_clear()

from app.services import ai_service
try:
    res = ai_service.generate_structured_json_groq('Respond with JSON: {"status": "ok", "message": "hello"}')
    print("Groq openai/gpt-oss-20b result:", res)
except Exception as e:
    print("openai/gpt-oss-20b failed:", e)

os.environ["GROQ_FALLBACK_MODEL"] = "qwen/qwen3.8-27b"
get_settings.cache_clear()
try:
    res2 = ai_service.generate_structured_json_groq('Respond with JSON: {"status": "ok", "message": "hello"}')
    print("Groq qwen/qwen3.8-27b result:", res2)
except Exception as e:
    print("qwen/qwen3.8-27b failed:", e)
