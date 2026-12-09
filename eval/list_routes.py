import sys
import os
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

from app.main import app
from fastapi.routing import APIRoute

for r in app.routes:
    if isinstance(r, APIRoute):
        print(f"{list(r.methods)} {r.path}")
