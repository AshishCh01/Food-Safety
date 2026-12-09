import sys
import os
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

from app.core.database import SessionLocal
from app.models.district import District
from app.models.division import Division
from app.models.user import User
from app.models.complaint import Complaint
from app.models.complaint_category import ComplaintCategory
from app.models.staff_profile import StaffProfile
from app.models.rag_document import RagDocument
from app.models.rag_document_chunk import RagDocumentChunk

db = SessionLocal()
try:
    print(f"Districts count: {db.query(District).count()}")
    for d in db.query(District).limit(5).all():
        print(f"  District: {d.name} (id: {d.id})")
    print(f"Categories count: {db.query(ComplaintCategory).count()}")
    for c in db.query(ComplaintCategory).limit(5).all():
        print(f"  Category: {c.name} (id: {c.id})")
    print(f"Users count: {db.query(User).count()}")
    for u in db.query(User).limit(10).all():
        print(f"  User: {u.email} ({u.role})")
    print(f"Complaints count: {db.query(Complaint).count()}")
    print(f"RAG Documents count: {db.query(RagDocument).count()}")
    print(f"RAG Chunks count: {db.query(RagDocumentChunk).count()}")
finally:
    db.close()
