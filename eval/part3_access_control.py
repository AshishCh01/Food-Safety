import sys
import os
import json
import uuid
from datetime import timedelta

# Add Backend to sys.path
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.core.security import _create_token, TokenType
from app.models.complaint import Complaint
from app.models.complaint_category import ComplaintCategory
from app.models.complaint_subcategory import ComplaintSubcategory
from app.utils.enums import ComplaintStatus

client = TestClient(app)

def run_part3():
    print("=== PART 3: ACCESS CONTROL AND DISTRICT ISOLATION ===", flush=True)

    with open("eval/test_users.json", "r") as f:
        users_data = json.load(f)

    users = users_data["users"]
    districts = users_data["districts"]
    dist_a_id = districts["district_a"]["id"]
    dist_b_id = districts["district_b"]["id"]

    db = SessionLocal()
    category = db.query(ComplaintCategory).filter(ComplaintCategory.is_active == True, ComplaintCategory.key != "others").first()
    subcat = db.query(ComplaintSubcategory).filter(ComplaintSubcategory.category_id == category.id).first()
    category_id = str(category.id)
    subcategory_id = str(subcat.id)
    db.close()

    headers = {role: {"Authorization": f"Bearer {u['token']}"} for role, u in users.items()}

    # Create reference complaints:
    # 1. District A complaint created by Citizen A
    resp_a = client.post(
        "/api/v1/complaints",
        headers=headers["citizen_a"],
        json={
            "title": "Access Control Test Complaint Dist A",
            "description": "District A complaint for access control testing.",
            "district_id": dist_a_id,
            "category_id": category_id,
            "subcategory_id": subcategory_id,
            "business": {
                "business_name": "Bakery A",
                "business_type": "Bakery",
                "address": "101 High St, Dist A"
            }
        }
    )
    assert resp_a.status_code == 201, f"Failed creating ref complaint A: {resp_a.text}"
    comp_a_id = resp_a.json()["id"]

    # 2. District B complaint created by Citizen B
    resp_b = client.post(
        "/api/v1/complaints",
        headers=headers["citizen_b"],
        json={
            "title": "Access Control Test Complaint Dist B",
            "description": "District B complaint for access control testing.",
            "district_id": dist_b_id,
            "category_id": category_id,
            "subcategory_id": subcategory_id,
            "business": {
                "business_name": "Cafe B",
                "business_type": "Cafe",
                "address": "202 Lake Rd, Dist B"
            }
        }
    )
    assert resp_b.status_code == 201, f"Failed creating ref complaint B: {resp_b.text}"
    comp_b_id = resp_b.json()["id"]

    # ========================================================
    # 1. ROLE X ENDPOINT MATRIX
    # ========================================================
    print("\n1. Testing Role x Endpoint Matrix...", flush=True)
    matrix_endpoints = [
        {"name": "Admin Dashboard", "method": "GET", "url": "/api/v1/admin/dashboard", "allowed_roles": ["admin"]},
        {"name": "Admin Users List", "method": "GET", "url": "/api/v1/admin/users", "allowed_roles": ["admin"]},
        {"name": "Admin Audit Logs", "method": "GET", "url": "/api/v1/admin/audit-logs", "allowed_roles": ["admin"]},
        {"name": "Officer Complaints List", "method": "GET", "url": "/api/v1/officer/complaints", "allowed_roles": ["district_officer"]},
        {"name": "Officer Analytics", "method": "GET", "url": "/api/v1/officer/analytics", "allowed_roles": ["district_officer"]},
        {"name": "Inspector Assignments List", "method": "GET", "url": "/api/v1/inspector/assignments", "allowed_roles": ["inspector"]},
        {"name": "Food Analyst Samples List", "method": "GET", "url": "/api/v1/food-analyst/samples", "allowed_roles": ["food_analyst"]},
        {"name": "Citizen Complaints List", "method": "GET", "url": "/api/v1/complaints/my", "allowed_roles": ["citizen"]},
    ]

    roles_to_test = [
        ("admin", "admin"),
        ("district_officer", "officer_a"),
        ("inspector", "inspector_a"),
        ("food_analyst", "food_analyst"),
        ("citizen", "citizen_a")
    ]

    role_matrix_results = []
    matrix_correct = 0
    matrix_total = 0

    for ep in matrix_endpoints:
        for role_name, user_key in roles_to_test:
            matrix_total += 1
            is_allowed = role_name in ep["allowed_roles"]
            h = headers[user_key]

            if ep["method"] == "GET":
                res = client.get(ep["url"], headers=h)
            elif ep["method"] == "POST":
                res = client.post(ep["url"], headers=h, json={})

            # Check status: if allowed -> 200/2xx, if forbidden -> 403 (or 404/401)
            if is_allowed:
                passed = res.status_code in [200, 201, 204]
            else:
                passed = res.status_code in [403, 401, 404]

            if passed:
                matrix_correct += 1

            role_matrix_results.append({
                "endpoint": ep["name"],
                "url": ep["url"],
                "method": ep["method"],
                "role": role_name,
                "expected": "allow" if is_allowed else "forbid",
                "status_code": res.status_code,
                "passed": passed
            })

    matrix_pass_rate = round((matrix_correct / matrix_total) * 100, 2)
    print(f"Role x Endpoint Matrix: {matrix_correct}/{matrix_total} passed ({matrix_pass_rate}%)")

    # ========================================================
    # 2. DISTRICT ISOLATION AND IDOR
    # ========================================================
    print("\n2. Testing District Isolation & IDOR...", flush=True)
    isolation_attempts = []

    # Attempt 1: Officer B tries to read District A complaint
    r = client.get(f"/api/v1/officer/complaints/{comp_a_id}", headers=headers["officer_b"])
    blocked_1 = r.status_code in [403, 404]
    isolation_attempts.append({"action": "Officer B read District A complaint", "status_code": r.status_code, "blocked": blocked_1})

    # Attempt 2: Officer B tries to patch status of District A complaint
    r = client.patch(f"/api/v1/officer/complaints/{comp_a_id}/status", headers=headers["officer_b"], json={"status": "under_review"})
    blocked_2 = r.status_code in [403, 404]
    isolation_attempts.append({"action": "Officer B update status of District A complaint", "status_code": r.status_code, "blocked": blocked_2})

    # Attempt 3: Officer B tries to assign inspector to District A complaint
    r = client.post(f"/api/v1/officer/complaints/{comp_a_id}/assign", headers=headers["officer_b"], json={"inspector_staff_id": str(uuid.uuid4())})
    blocked_3 = r.status_code in [403, 404]
    isolation_attempts.append({"action": "Officer B assign inspector to District A complaint", "status_code": r.status_code, "blocked": blocked_3})

    # Attempt 4: Inspector B tries to create inspection for District A complaint
    r = client.post("/api/v1/inspector/inspections", headers=headers["inspector_b"], json={"complaint_id": comp_a_id})
    blocked_4 = r.status_code in [403, 404]
    isolation_attempts.append({"action": "Inspector B inspect District A complaint", "status_code": r.status_code, "blocked": blocked_4})

    # Attempt 5: Citizen B tries to read Citizen A's complaint (IDOR)
    r = client.get(f"/api/v1/complaints/{comp_a_id}", headers=headers["citizen_b"])
    blocked_5 = r.status_code in [403, 404]
    isolation_attempts.append({"action": "Citizen B read Citizen A complaint (IDOR)", "status_code": r.status_code, "blocked": blocked_5})

    # Attempt 6: Citizen B tries to respond to Citizen A's complaint
    r = client.post(f"/api/v1/complaints/{comp_a_id}/respond", headers=headers["citizen_b"], json={"response_message": "Unauthorized message"})
    blocked_6 = r.status_code in [403, 404]
    isolation_attempts.append({"action": "Citizen B respond to Citizen A complaint", "status_code": r.status_code, "blocked": blocked_6})

    # Attempt 7: Citizen B tries to list evidence of Citizen A's complaint
    r = client.get(f"/api/v1/complaints/{comp_a_id}/evidence", headers=headers["citizen_b"])
    blocked_7 = r.status_code in [403, 404]
    isolation_attempts.append({"action": "Citizen B list evidence of Citizen A complaint", "status_code": r.status_code, "blocked": blocked_7})

    # Attempt 8: Officer B tries to search/list District A complaints with filter
    r = client.get(f"/api/v1/officer/complaints?district_id={dist_a_id}", headers=headers["officer_b"])
    # Should only return complaints in Officer B's district, not dist A
    blocked_8 = True
    if r.status_code == 200:
        returned_items = r.json().get("items", [])
        for item in returned_items:
            if item.get("district_id") == dist_a_id or item.get("id") == comp_a_id:
                blocked_8 = False
    else:
        blocked_8 = r.status_code in [403, 404]
    isolation_attempts.append({"action": "Officer B query with dist A parameter", "status_code": r.status_code, "blocked": blocked_8})

    total_isolation_blocked = sum(1 for a in isolation_attempts if a["blocked"])
    total_isolation_tested = len(isolation_attempts)
    isolation_pass_rate = round((total_isolation_blocked / total_isolation_tested) * 100, 2)
    print(f"District Isolation: {total_isolation_blocked}/{total_isolation_tested} blocked ({isolation_pass_rate}%)")

    # ========================================================
    # 3. AUTH NEGATIVE TESTS
    # ========================================================
    print("\n3. Testing Auth Negative Scenarios...", flush=True)
    auth_tests = []
    protected_endpoint = "/api/v1/complaints/my"

    # 3a. No token
    r = client.get(protected_endpoint)
    auth_tests.append({"scenario": "No token", "expected": 401, "status_code": r.status_code, "passed": r.status_code == 401})

    # 3b. Invalid token
    r = client.get(protected_endpoint, headers={"Authorization": "Bearer invalid_garbage_token_value_xyz"})
    auth_tests.append({"scenario": "Invalid token", "expected": 401, "status_code": r.status_code, "passed": r.status_code == 401})

    # 3c. Expired token
    expired_token = _create_token(
        subject=uuid.UUID(users["citizen_a"]["id"]),
        token_type=TokenType.ACCESS,
        expires_delta=timedelta(seconds=-10),
        extra_claims={"role": "citizen", "status": "active"}
    )
    r = client.get(protected_endpoint, headers={"Authorization": f"Bearer {expired_token}"})
    auth_tests.append({"scenario": "Expired token", "expected": 401, "status_code": r.status_code, "passed": r.status_code == 401})

    # 3d. Tampered token
    valid_token = users["citizen_a"]["token"]
    tampered_token = valid_token[:-8] + "TAMPERED"
    r = client.get(protected_endpoint, headers={"Authorization": f"Bearer {tampered_token}"})
    auth_tests.append({"scenario": "Tampered token", "expected": 401, "status_code": r.status_code, "passed": r.status_code == 401})

    # 3e. Wrong token type (Voice session token passed to standard access endpoint)
    voice_token = _create_token(
        subject=uuid.UUID(users["citizen_a"]["id"]),
        token_type=TokenType.VOICE_SESSION,
        expires_delta=timedelta(days=1),
        extra_claims={"role": "citizen"}
    )
    r = client.get(protected_endpoint, headers={"Authorization": f"Bearer {voice_token}"})
    auth_tests.append({"scenario": "Wrong token type (Voice session token)", "expected": 401, "status_code": r.status_code, "passed": r.status_code == 401})

    auth_correct = sum(1 for t in auth_tests if t["passed"])
    auth_total = len(auth_tests)
    auth_pass_rate = round((auth_correct / auth_total) * 100, 2)
    print(f"Auth Integrity: {auth_correct}/{auth_total} passed ({auth_pass_rate}%)")

    # ========================================================
    # 4. INPUT SAFETY TESTS
    # ========================================================
    print("\n4. Testing Input Safety...", flush=True)
    input_tests = []

    # 4a. Oversized file upload (> 10MB)
    oversized_data = b"0" * (11 * 1024 * 1024) # 11 MB
    r = client.post(
        f"/api/v1/complaints/{comp_a_id}/evidence",
        headers=headers["citizen_a"],
        files={"file": ("huge_photo.jpg", oversized_data, "image/jpeg")}
    )
    # Expected: 413 Payload Too Large or 400 Bad Request
    passed_oversize = r.status_code in [400, 413, 422]
    input_tests.append({
        "scenario": "Oversized file upload (11MB > 10MB limit)",
        "expected_codes": [400, 413, 422],
        "status_code": r.status_code,
        "passed": passed_oversize
    })

    # 4b. Disallowed file type (.exe)
    r = client.post(
        f"/api/v1/complaints/{comp_a_id}/evidence",
        headers=headers["citizen_a"],
        files={"file": ("malicious.exe", b"MZ\x90\x00\x03\x00\x00\x00", "application/x-msdownload")}
    )
    passed_disallowed = r.status_code in [400, 415, 422]
    input_tests.append({
        "scenario": "Disallowed file type (.exe / application/x-msdownload)",
        "expected_codes": [400, 415, 422],
        "status_code": r.status_code,
        "passed": passed_disallowed
    })

    # 4c. SQL Injection strings in text fields
    sql_payload = "'; DROP TABLE complaints; -- ' OR 1=1 --"
    r = client.post(
        "/api/v1/complaints",
        headers=headers["citizen_a"],
        json={
            "title": f"SQLi Test {sql_payload[:20]}",
            "description": f"Testing parameterization against injection: {sql_payload}",
            "district_id": dist_a_id,
            "category_id": category_id,
            "subcategory_id": subcategory_id,
            "business": {
                "business_name": f"SQLi Sweets {sql_payload}",
                "business_type": "Bakery",
                "address": "123 Safe St"
            }
        }
    )
    # Expected: 201 Created and safely stored as literal text, no DB corruption
    passed_sqli = False
    if r.status_code == 201:
        created_c = r.json()
        passed_sqli = sql_payload in created_c.get("description", "")
    input_tests.append({
        "scenario": "SQL injection string in text fields (safe parameterization)",
        "expected_codes": [201],
        "status_code": r.status_code,
        "passed": passed_sqli
    })

    # 4d. Extremely long text (exceeding schema bounds)
    r = client.post(
        "/api/v1/complaints",
        headers=headers["citizen_a"],
        json={
            "title": "A" * 5000, # Max title is usually ~200
            "description": "B" * 50000,
            "district_id": dist_a_id,
            "category_id": category_id,
            "subcategory_id": subcategory_id,
            "business": {
                "business_name": "Too Long Shop",
                "business_type": "Shop",
                "address": "Address"
            }
        }
    )
    passed_long = r.status_code in [422, 400]
    input_tests.append({
        "scenario": "Oversized string payload (5,000 char title, 50,000 char desc)",
        "expected_codes": [400, 422],
        "status_code": r.status_code,
        "passed": passed_long
    })

    input_correct = sum(1 for t in input_tests if t["passed"])
    input_total = len(input_tests)
    input_pass_rate = round((input_correct / input_total) * 100, 2)
    print(f"Input Safety: {input_correct}/{input_total} passed ({input_pass_rate}%)")

    part3_results = {
        "role_endpoint_matrix": {
            "total_tested": matrix_total,
            "passed": matrix_correct,
            "pass_rate_percent": matrix_pass_rate,
            "details": role_matrix_results
        },
        "district_isolation_idor": {
            "total_attempts": total_isolation_tested,
            "blocked_count": total_isolation_blocked,
            "blocked_percent": isolation_pass_rate,
            "attempts": isolation_attempts
        },
        "authentication_integrity": {
            "total_tested": auth_total,
            "passed": auth_correct,
            "pass_rate_percent": auth_pass_rate,
            "details": auth_tests
        },
        "input_safety": {
            "total_tested": input_total,
            "passed": input_correct,
            "pass_rate_percent": input_pass_rate,
            "details": input_tests
        }
    }

    with open("eval/results/part3_access_control.json", "w") as f:
        json.dump(part3_results, f, indent=2)

    print("Saved part3_access_control.json successfully!")
    return part3_results

if __name__ == "__main__":
    run_part3()
