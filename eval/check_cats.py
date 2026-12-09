import sys
import os
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

from app.core.database import SessionLocal
from app.models.complaint_category import ComplaintCategory
from app.models.complaint_subcategory import ComplaintSubcategory

db = SessionLocal()
cats = db.query(ComplaintCategory).all()
print(f"Total categories: {len(cats)}")
for c in cats:
    print(f"ID: {c.id}, key: '{c.key}', name: '{c.name}', is_active: {c.is_active}")
    subs = db.query(ComplaintSubcategory).filter(ComplaintSubcategory.category_id == c.id).all()
    print(f"  Subcategories ({len(subs)}):")
    for s in subs:
        print(f"    Sub ID: {s.id}, name: '{s.name}'")
db.close()
