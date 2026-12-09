import sys
import os
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

from app.core.database import SessionLocal, engine
from sqlalchemy import text

print("Connecting to DB...")
with engine.connect() as conn:
    res = conn.execute(text("SELECT 1")).scalar()
    print("DB Connection successful:", res)
    vec_res = conn.execute(text("SELECT installed_version FROM pg_available_extensions WHERE name = 'vector'")).scalar()
    print("pgvector extension installed version:", vec_res)
    # Check if vector extension is enabled in current database
    ext_res = conn.execute(text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")).scalar()
    print("pgvector enabled in current DB:", ext_res)
    # Check postgis as well
    gis_res = conn.execute(text("SELECT extversion FROM pg_extension WHERE extname = 'postgis'")).scalar()
    print("postgis enabled in current DB:", gis_res)
