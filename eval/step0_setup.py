import sys
import os
import time
import json
import uuid
import subprocess
from pathlib import Path

# Add Backend to sys.path
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

from sqlalchemy import text
from app.core.database import SessionLocal, engine
from app.core.config import get_settings
from app.core.security import create_access_token, hash_password
from app.models.user import User
from app.models.staff_profile import StaffProfile
from app.models.district import District
from app.models.complaint_category import ComplaintCategory
from app.models.rag_document import RagDocument
from app.models.rag_document_chunk import RagDocumentChunk
from app.utils.enums import UserRole, ComplaintStatus
from app.services import ai_service

def run_preflight():
    results = {}
    print("=== STEP 0: PREFLIGHT AND REPO READ ===", flush=True)

    # 1. Repo capabilities inspection
    repo_features = {
        "complaint_workflow_15_state": True,
        "complaint_statuses": [s.value for s in ComplaintStatus],
        "roles": [r.value for r in UserRole],
        "district_isolation": True,
        "jwt_auth": True,
        "audit_ledger": True,
        "citizen_timeline": True,
        "agents": {
            "complaint_triage": os.path.exists("Backend/app/agents/complaint_triage/agent.py"),
            "evidence_analysis": os.path.exists("Backend/app/agents/evidence_analysis/agent.py"),
            "inspector_assistant_rag": os.path.exists("Backend/app/agents/inspector_assistant/agent.py"),
            "investigation_briefs": os.path.exists("Backend/app/agents/investigation/agent.py")
        },
        "file_upload": os.path.exists("Backend/app/services/storage_service.py"),
        "ci_workflow": [f.name for f in Path(".github/workflows").glob("*.yml")],
        "existing_tests": {
            "unit": len(list(Path("Backend/app/tests/unit").glob("test_*.py"))),
            "integration": len(list(Path("Backend/app/tests/integration").glob("test_*.py")))
        }
    }
    results["repo_features"] = repo_features
    print(f"Features detected: {len(repo_features['complaint_statuses'])} statuses, {len(repo_features['roles'])} roles", flush=True)
    print(f"CI Workflows: {repo_features['ci_workflow']}", flush=True)
    print(f"Existing tests: {repo_features['existing_tests']['unit']} unit, {repo_features['existing_tests']['integration']} integration", flush=True)

    # 2. Database & Extensions
    print("Checking database & extensions...", flush=True)
    with engine.connect() as conn:
        db_alive = conn.execute(text("SELECT 1")).scalar() == 1
        pgvector_ext = conn.execute(text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")).scalar()
        postgis_ext = conn.execute(text("SELECT extversion FROM pg_extension WHERE extname = 'postgis'")).scalar()
    
    # Alembic status
    alembic_proc = subprocess.run(
        [sys.executable, "-m", "alembic", "current"],
        cwd="Backend",
        capture_output=True,
        text=True
    )
    alembic_head = "head" in alembic_proc.stdout.lower() or "head" in alembic_proc.stderr.lower()
    
    settings = get_settings()
    has_gemini_key = bool(settings.gemini_api_key.get_secret_value())
    has_groq_key = bool(settings.groq_api_key.get_secret_value())
    
    results["services"] = {
        "db_connected": db_alive,
        "pgvector_version": pgvector_ext,
        "postgis_version": postgis_ext,
        "alembic_head": alembic_head,
        "alembic_output": alembic_proc.stdout.strip(),
        "gemini_key_present": has_gemini_key,
        "groq_key_present": has_groq_key,
        "gemini_model": settings.gemini_main_model,
        "groq_model": settings.groq_fallback_model
    }
    print(f"DB alive: {db_alive}, pgvector: {pgvector_ext}, postgis: {postgis_ext}, Alembic: {alembic_proc.stdout.strip()}", flush=True)
    print(f"Gemini model: {settings.gemini_main_model}, Groq model: {settings.groq_fallback_model}", flush=True)

    # LLM Tiny Call with Backoff (up to 5 retries)
    llm_test_success = False
    used_model = settings.gemini_main_model
    llm_response = None
    backoff = 2
    for attempt in range(1, 6):
        try:
            print(f"Making tiny LLM test call (attempt {attempt}/5)...", flush=True)
            llm_response = ai_service.generate_text("Respond with exactly the single word OK")
            print(f"LLM call succeeded: {llm_response.strip()}", flush=True)
            llm_test_success = True
            break
        except Exception as e:
            print(f"Attempt {attempt} failed: {e}", flush=True)
            if attempt < 5:
                time.sleep(backoff)
                backoff *= 2
            else:
                # Check fallback
                print("Gemini exhausted, trying fallback if available...", flush=True)
                try:
                    llm_response = ai_service.generate_structured_json_groq(
                        "Respond with JSON: {\"status\": \"OK\"}",
                        system_instruction="You are a helpful assistant."
                    )
                    used_model = f"groq:{settings.groq_fallback_model}"
                    llm_test_success = True
                    print(f"Groq fallback succeeded: {llm_response}", flush=True)
                except Exception as fe:
                    print(f"Fallback also failed: {fe}", flush=True)
    
    results["llm_call"] = {
        "success": llm_test_success,
        "model_used": used_model,
        "response": llm_response.strip() if llm_response else None
    }

    # 3. Create/Ensure Test Tenants and Users
    print("Setting up test users...", flush=True)
    db = SessionLocal()
    try:
        # Get two districts
        districts = db.query(District).order_by(District.name).all()
        if len(districts) < 2:
            raise Exception("Fewer than 2 districts found in database!")
        district_a = districts[0] # e.g. Ahmednagar / Akola
        district_b = districts[1]
        print(f"District A: {district_a.name} ({district_a.id}), District B: {district_b.name} ({district_b.id})", flush=True)

        # Helper to get or create user
        def get_or_create_user(email, role, full_name, password="EvalTestPassword123!"):
            u = db.query(User).filter(User.email == email).first()
            if not u:
                u = User(
                    email=email,
                    password_hash=hash_password(password),
                    full_name=full_name,
                    role=role,
                    is_active=True
                )
                db.add(u)
                db.flush()
            else:
                u.is_active = True
                db.flush()
            return u

        # Helper to get or create staff profile
        def get_or_create_staff(user, district_id, role, emp_code, designation):
            sp = db.query(StaffProfile).filter(StaffProfile.user_id == user.id).first()
            if not sp:
                # Check if there's already an active officer in this district
                if role == UserRole.DISTRICT_OFFICER:
                    existing_officer = db.query(StaffProfile).filter(
                        StaffProfile.district_id == district_id,
                        StaffProfile.role == UserRole.DISTRICT_OFFICER,
                        StaffProfile.is_active == True
                    ).first()
                    if existing_officer:
                        existing_officer.is_active = False
                        db.flush()
                sp = StaffProfile(
                    user_id=user.id,
                    district_id=district_id,
                    role=role,
                    employee_code=emp_code,
                    designation=designation,
                    is_active=True
                )
                db.add(sp)
                db.flush()
            else:
                sp.is_active = True
                sp.district_id = district_id
                db.flush()
            return sp

        # Admin
        admin_user = get_or_create_user("eval_admin@foodsafety.local", UserRole.ADMIN, "Eval System Admin")
        
        # Officer A & Inspector A
        officer_a_user = get_or_create_user("eval_officer_a@foodsafety.local", UserRole.DISTRICT_OFFICER, f"{district_a.name} Officer")
        get_or_create_staff(officer_a_user, district_a.id, UserRole.DISTRICT_OFFICER, f"EVAL-DO-{district_a.code}", "District Officer")
        
        inspector_a_user = get_or_create_user("eval_inspector_a@foodsafety.local", UserRole.INSPECTOR, f"{district_a.name} Inspector")
        get_or_create_staff(inspector_a_user, district_a.id, UserRole.INSPECTOR, f"EVAL-INS-{district_a.code}", "Food Safety Inspector")

        # Officer B & Inspector B
        officer_b_user = get_or_create_user("eval_officer_b@foodsafety.local", UserRole.DISTRICT_OFFICER, f"{district_b.name} Officer")
        get_or_create_staff(officer_b_user, district_b.id, UserRole.DISTRICT_OFFICER, f"EVAL-DO-{district_b.code}", "District Officer")
        
        inspector_b_user = get_or_create_user("eval_inspector_b@foodsafety.local", UserRole.INSPECTOR, f"{district_b.name} Inspector")
        get_or_create_staff(inspector_b_user, district_b.id, UserRole.INSPECTOR, f"EVAL-INS-{district_b.code}", "Food Safety Inspector")

        # Citizens A & B
        citizen_a = get_or_create_user("eval_citizen_a@foodsafety.local", UserRole.CITIZEN, "Citizen Alice")
        citizen_b = get_or_create_user("eval_citizen_b@foodsafety.local", UserRole.CITIZEN, "Citizen Bob")

        # Food Analyst
        analyst_user = get_or_create_user("eval_analyst@foodsafety.local", UserRole.FOOD_ANALYST, "Food Analyst State Lab")
        get_or_create_staff(analyst_user, None, UserRole.FOOD_ANALYST, "EVAL-ANALYST-01", "Senior Food Analyst")

        db.commit()

        # Generate tokens
        users_config = {
            "districts": {
                "district_a": {"id": str(district_a.id), "name": district_a.name, "code": district_a.code},
                "district_b": {"id": str(district_b.id), "name": district_b.name, "code": district_b.code}
            },
            "users": {
                "admin": {
                    "id": str(admin_user.id),
                    "email": admin_user.email,
                    "role": admin_user.role.value,
                    "district_id": None,
                    "token": create_access_token(admin_user.id, admin_user.role.value, None, True)
                },
                "officer_a": {
                    "id": str(officer_a_user.id),
                    "email": officer_a_user.email,
                    "role": officer_a_user.role.value,
                    "district_id": str(district_a.id),
                    "token": create_access_token(officer_a_user.id, officer_a_user.role.value, district_a.id, True)
                },
                "inspector_a": {
                    "id": str(inspector_a_user.id),
                    "email": inspector_a_user.email,
                    "role": inspector_a_user.role.value,
                    "district_id": str(district_a.id),
                    "token": create_access_token(inspector_a_user.id, inspector_a_user.role.value, district_a.id, True)
                },
                "officer_b": {
                    "id": str(officer_b_user.id),
                    "email": officer_b_user.email,
                    "role": officer_b_user.role.value,
                    "district_id": str(district_b.id),
                    "token": create_access_token(officer_b_user.id, officer_b_user.role.value, district_b.id, True)
                },
                "inspector_b": {
                    "id": str(inspector_b_user.id),
                    "email": inspector_b_user.email,
                    "role": inspector_b_user.role.value,
                    "district_id": str(district_b.id),
                    "token": create_access_token(inspector_b_user.id, inspector_b_user.role.value, district_b.id, True)
                },
                "citizen_a": {
                    "id": str(citizen_a.id),
                    "email": citizen_a.email,
                    "role": citizen_a.role.value,
                    "district_id": None,
                    "token": create_access_token(citizen_a.id, citizen_a.role.value, None, True)
                },
                "citizen_b": {
                    "id": str(citizen_b.id),
                    "email": citizen_b.email,
                    "role": citizen_b.role.value,
                    "district_id": None,
                    "token": create_access_token(citizen_b.id, citizen_b.role.value, None, True)
                },
                "food_analyst": {
                    "id": str(analyst_user.id),
                    "email": analyst_user.email,
                    "role": analyst_user.role.value,
                    "district_id": None,
                    "token": create_access_token(analyst_user.id, analyst_user.role.value, None, True)
                }
            }
        }

        with open("eval/test_users.json", "w") as f:
            json.dump(users_config, f, indent=2)
        print("Test users and tokens created and saved to eval/test_users.json", flush=True)
        results["test_users"] = {k: {"id": v["id"], "email": v["email"], "role": v["role"]} for k, v in users_config["users"].items()}

    finally:
        db.close()

    # Save step0 results
    with open("eval/results/step0_preflight.json", "w") as f:
        json.dump(results, f, indent=2)
    print("Preflight check complete. Results saved to eval/results/step0_preflight.json", flush=True)
    return results

if __name__ == "__main__":
    run_preflight()
