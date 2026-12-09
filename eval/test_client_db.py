import sys
import os
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
resp = client.get("/health")
print("Health check status:", resp.status_code, resp.json())
