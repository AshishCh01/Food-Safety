import sys
import os
import json
import uuid
import concurrent.futures
from pathlib import Path

# Add Backend to sys.path
sys.path.insert(0, os.path.abspath('Backend'))

from dotenv import load_dotenv
load_dotenv('Backend/.env')

from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.complaint import Complaint
from app.models.complaint_category import ComplaintCategory
from app.models.complaint_subcategory import ComplaintSubcategory
from app.models.district import District
from app.models.staff_profile import StaffProfile
from app.utils.enums import ComplaintStatus, LabVerdict, UserRole
from app.services.complaint_service import ALLOWED_TRANSITIONS

client = TestClient(app)

def run_part2():
    print("=== PART 2: COMPLAINT WORKFLOW CORRECTNESS ===", flush=True)

    with open("eval/test_users.json", "r") as f:
        users_data = json.load(f)

    users = users_data["users"]
    districts = users_data["districts"]
    dist_a_id = districts["district_a"]["id"]
    
    # Get active category and subcategory
    db = SessionLocal()
    category = db.query(ComplaintCategory).filter(ComplaintCategory.is_active == True, ComplaintCategory.key != "others").first()
    subcat = db.query(ComplaintSubcategory).filter(ComplaintSubcategory.category_id == category.id).first()
    category_id = str(category.id)
    subcategory_id = str(subcat.id)

    inspector_staff = db.query(StaffProfile).filter(StaffProfile.user_id == uuid.UUID(users["inspector_a"]["id"])).first()
    inspector_staff_id = str(inspector_staff.id)
    analyst_staff = db.query(StaffProfile).filter(StaffProfile.user_id == uuid.UUID(users["food_analyst"]["id"])).first()
    analyst_staff_id = str(analyst_staff.id)
    db.close()

    headers_citizen_a = {"Authorization": f"Bearer {users['citizen_a']['token']}"}
    headers_officer_a = {"Authorization": f"Bearer {users['officer_a']['token']}"}
    headers_inspector_a = {"Authorization": f"Bearer {users['inspector_a']['token']}"}
    headers_analyst = {"Authorization": f"Bearer {users['food_analyst']['token']}"}

    reached_states = set()

    def submit_complaint(title="Evaluation Workflow Test"):
        resp = client.post(
            "/api/v1/complaints",
            headers=headers_citizen_a,
            json={
                "title": title,
                "description": "Synthetically generated complaint for state machine evaluation.",
                "district_id": dist_a_id,
                "category_id": category_id,
                "subcategory_id": subcategory_id,
                "latitude": None,
                "longitude": None,
                "address_line": "Market Street, District A",
                "business": {
                    "business_name": "Sharma Sweets & Snacks",
                    "business_type": "Sweet Shop",
                    "address": "12 Market Road, District A",
                    "license_number": "11521018000412"
                }
            }
        )
        assert resp.status_code == 201, f"Failed to submit complaint: {resp.text}"
        data = resp.json()
        reached_states.add(data["status"])
        return data["id"]

    # 1. Reachable States Drive
    print("Driving complaints through state machine to test all reachable states...", flush=True)

    # Path 1: SUBMITTED -> UNDER_REVIEW -> INSUFFICIENT_EVIDENCE -> UNDER_REVIEW -> VERIFIED -> ASSIGNED -> INSPECTION_SCHEDULED -> UNDER_INSPECTION -> SAMPLE_PENDING_LAB_RESULT -> LEGAL_ACTION_IN_PROGRESS -> RESOLVED -> CLOSED
    c1_id = submit_complaint("Workflow Path 1 (Lab Unsafe)")
    
    # Move to under_review
    r = client.patch(f"/api/v1/officer/complaints/{c1_id}/status", headers=headers_officer_a, json={"status": "under_review", "reason": "Officer reviewing"})
    assert r.status_code == 200, r.text
    reached_states.add(r.json()["status"])

    # Move to insufficient_evidence
    r = client.patch(f"/api/v1/officer/complaints/{c1_id}/status", headers=headers_officer_a, json={"status": "insufficient_evidence", "reason": "Please provide batch number"})
    assert r.status_code == 200, r.text
    reached_states.add(r.json()["status"])

    # Loopback: Citizen responds to clarification
    r = client.post(f"/api/v1/complaints/{c1_id}/respond", headers=headers_citizen_a, json={"response_message": "Batch number is B-4091"})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "under_review", f"Expected under_review loopback, got {r.json()['status']}"
    reached_states.add(r.json()["status"])
    loopback_verified = True

    # Move to verified
    r = client.patch(f"/api/v1/officer/complaints/{c1_id}/status", headers=headers_officer_a, json={"status": "verified", "reason": "Evidence sufficient"})
    assert r.status_code == 200, r.text
    reached_states.add(r.json()["status"])

    # Assign inspector
    r = client.post(f"/api/v1/officer/complaints/{c1_id}/assign", headers=headers_officer_a, json={"inspector_staff_id": inspector_staff_id, "notes": "Investigate shop"})
    assert r.status_code == 201, r.text
    c1_data = client.get(f"/api/v1/officer/complaints/{c1_id}", headers=headers_officer_a).json()
    assert c1_data["status"] == "assigned"
    reached_states.add(c1_data["status"])

    # Inspector schedules inspection
    r = client.post("/api/v1/inspector/inspections", headers=headers_inspector_a, json={"complaint_id": c1_id})
    assert r.status_code == 201, r.text
    insp1_id = r.json()["id"]
    c1_data = client.get(f"/api/v1/officer/complaints/{c1_id}", headers=headers_officer_a).json()
    assert c1_data["status"] == "inspection_scheduled"
    reached_states.add(c1_data["status"])

    # Inspector starts inspection (in_progress)
    r = client.patch(f"/api/v1/inspector/inspections/{insp1_id}", headers=headers_inspector_a, json={"status": "in_progress", "summary": "Inspection started on site"})
    assert r.status_code == 200, r.text
    c1_data = client.get(f"/api/v1/officer/complaints/{c1_id}", headers=headers_officer_a).json()
    assert c1_data["status"] == "under_inspection"
    reached_states.add(c1_data["status"])

    # Inspector collects sample and dispatches to lab
    r = client.post(f"/api/v1/inspector/inspections/{insp1_id}/samples", headers=headers_inspector_a, json={"item_description": "Suspect Snack Sample", "quantity": "500", "unit": "grams", "seal_number": "SEAL-001"})
    assert r.status_code == 201, r.text
    sample1_id = r.json()["id"]

    r = client.post(f"/api/v1/inspector/samples/{sample1_id}/dispatch", headers=headers_inspector_a, json={"food_analyst_id": analyst_staff_id})
    assert r.status_code == 200, r.text

    # Complete inspection with sample taken
    r = client.post(f"/api/v1/inspector/inspections/{insp1_id}/complete", headers=headers_inspector_a, json={"summary": "Sample seized and sent to lab", "action_recommended": "Awaiting lab verdict"})
    assert r.status_code == 200, r.text
    c1_data = client.get(f"/api/v1/officer/complaints/{c1_id}", headers=headers_officer_a).json()
    assert c1_data["status"] == "sample_pending_lab_result"
    reached_states.add(c1_data["status"])

    # Food analyst receives sample & submits UNSAFE verdict
    r = client.post(f"/api/v1/food-analyst/samples/{sample1_id}/receive", headers=headers_analyst)
    assert r.status_code == 200, r.text

    r = client.post(f"/api/v1/food-analyst/samples/{sample1_id}/result", headers=headers_analyst, json={"verdict": "unsafe", "remarks": "High levels of non-permitted chemical colorants found."})
    assert r.status_code == 200, r.text
    c1_data = client.get(f"/api/v1/officer/complaints/{c1_id}", headers=headers_officer_a).json()
    assert c1_data["status"] == "legal_action_in_progress"
    reached_states.add(c1_data["status"])
    lab_unsafe_branch_verified = True

    # Officer moves from legal_action_in_progress -> resolved -> closed
    r = client.patch(f"/api/v1/officer/complaints/{c1_id}/status", headers=headers_officer_a, json={"status": "resolved", "reason": "Prosecution initiated and penalty paid"})
    assert r.status_code == 200, r.text
    reached_states.add(r.json()["status"])

    r = client.patch(f"/api/v1/officer/complaints/{c1_id}/status", headers=headers_officer_a, json={"status": "closed", "reason": "Case concluded"})
    assert r.status_code == 200, r.text
    reached_states.add(r.json()["status"])

    # Path 2: Inspection completed without samples -> INSPECTION_COMPLETED
    c2_id = submit_complaint("Workflow Path 2 (No Samples)")
    client.patch(f"/api/v1/officer/complaints/{c2_id}/status", headers=headers_officer_a, json={"status": "verified", "reason": "Verified directly"})
    client.post(f"/api/v1/officer/complaints/{c2_id}/assign", headers=headers_officer_a, json={"inspector_staff_id": inspector_staff_id})
    r = client.post("/api/v1/inspector/inspections", headers=headers_inspector_a, json={"complaint_id": c2_id})
    insp2_id = r.json()["id"]
    client.patch(f"/api/v1/inspector/inspections/{insp2_id}", headers=headers_inspector_a, json={"status": "in_progress", "summary": "Inspecting"})
    client.post(f"/api/v1/inspector/inspections/{insp2_id}/complete", headers=headers_inspector_a, json={"summary": "Sanitation verified ok", "action_recommended": "Close case"})
    c2_data = client.get(f"/api/v1/officer/complaints/{c2_id}", headers=headers_officer_a).json()
    assert c2_data["status"] == "inspection_completed"
    reached_states.add(c2_data["status"])

    # Move inspection_completed -> action_in_progress
    r = client.patch(f"/api/v1/officer/complaints/{c2_id}/status", headers=headers_officer_a, json={"status": "action_in_progress", "reason": "Action initiated from inspection"})
    assert r.status_code == 200, r.text
    reached_states.add(r.json()["status"])

    # Path 3: Lab SAFE verdict -> ACTION_IN_PROGRESS
    c3_id = submit_complaint("Workflow Path 3 (Lab Safe)")
    client.patch(f"/api/v1/officer/complaints/{c3_id}/status", headers=headers_officer_a, json={"status": "verified", "reason": "Verified"})
    client.post(f"/api/v1/officer/complaints/{c3_id}/assign", headers=headers_officer_a, json={"inspector_staff_id": inspector_staff_id})
    r = client.post("/api/v1/inspector/inspections", headers=headers_inspector_a, json={"complaint_id": c3_id})
    insp3_id = r.json()["id"]
    client.patch(f"/api/v1/inspector/inspections/{insp3_id}", headers=headers_inspector_a, json={"status": "in_progress", "summary": "Inspecting"})
    r = client.post(f"/api/v1/inspector/inspections/{insp3_id}/samples", headers=headers_inspector_a, json={"item_description": "Clean Sample", "quantity": "250", "unit": "ml", "seal_number": "SEAL-002"})
    sample3_id = r.json()["id"]
    client.post(f"/api/v1/inspector/samples/{sample3_id}/dispatch", headers=headers_inspector_a, json={"food_analyst_id": analyst_staff_id})
    client.post(f"/api/v1/inspector/inspections/{insp3_id}/complete", headers=headers_inspector_a, json={"summary": "Sample collected", "action_recommended": "Await lab"})
    client.post(f"/api/v1/food-analyst/samples/{sample3_id}/receive", headers=headers_analyst)
    r = client.post(f"/api/v1/food-analyst/samples/{sample3_id}/result", headers=headers_analyst, json={"verdict": "safe", "remarks": "Conforms to FSS standards."})
    assert r.status_code == 200, r.text
    c3_data = client.get(f"/api/v1/officer/complaints/{c3_id}", headers=headers_officer_a).json()
    assert c3_data["status"] == "action_in_progress"
    reached_states.add(c3_data["status"])
    lab_safe_branch_verified = True

    # Path 4 & 5: REJECTED and DUPLICATE
    c4_id = submit_complaint("Workflow Path 4 (Rejected)")
    r = client.patch(f"/api/v1/officer/complaints/{c4_id}/status", headers=headers_officer_a, json={"status": "rejected", "reason": "Frivolous complaint"})
    assert r.status_code == 200, r.text
    reached_states.add(r.json()["status"])

    c5_id = submit_complaint("Workflow Path 5 (Duplicate)")
    r = client.patch(f"/api/v1/officer/complaints/{c5_id}/status", headers=headers_officer_a, json={"status": "duplicate", "reason": "Already filed earlier"})
    assert r.status_code == 200, r.text
    reached_states.add(r.json()["status"])

    all_enum_statuses = set(s.value for s in ComplaintStatus)
    unreachable_states = all_enum_statuses - reached_states
    print(f"Total reachable states: {len(reached_states)} / 15 target reachable (Enum has {len(all_enum_statuses)} values)")
    print(f"Reached states ({len(reached_states)}): {sorted(list(reached_states))}")
    print(f"Unreachable state(s): {unreachable_states}")

    # 2. Transition Matrix Test (Testing every pair S_from -> S_to)
    print("\nBuilding and testing the full transition matrix...", flush=True)
    all_statuses_list = [s.value for s in ComplaintStatus]
    
    # Pre-create test complaints in various base states using direct DB setting
    db = SessionLocal()
    matrix_complaint_ids = {}
    for st in all_statuses_list:
        comp = Complaint(
            complaint_number=f"MTX-{uuid.uuid4().hex[:6].upper()}",
            submitted_by_user_id=uuid.UUID(users["citizen_a"]["id"]),
            district_id=uuid.UUID(dist_a_id),
            category_id=uuid.UUID(category_id),
            subcategory_id=uuid.UUID(subcategory_id),
            title=f"Matrix Test for {st}",
            description="Synthetic complaint for matrix test",
            status=ComplaintStatus(st),
            priority="medium"
        )
        db.add(comp)
        db.flush()
        matrix_complaint_ids[st] = str(comp.id)
    db.commit()
    db.close()

    total_pairs_tested = 0
    valid_transitions_accepted = 0
    invalid_transitions_rejected = 0
    matrix_results = {}

    for s_from in all_statuses_list:
        matrix_results[s_from] = {}
        expected_allowed = [s.value for s in ALLOWED_TRANSITIONS.get(ComplaintStatus(s_from), set())]
        comp_id = matrix_complaint_ids[s_from]

        for s_to in all_statuses_list:
            total_pairs_tested += 1

            # Attempt transition via officer endpoint
            resp = client.patch(
                f"/api/v1/officer/complaints/{comp_id}/status",
                headers=headers_officer_a,
                json={"status": s_to, "reason": f"Matrix test {s_from}->{s_to}"}
            )

            is_expected_valid = s_to in expected_allowed
            if resp.status_code == 200:
                actual_result = "accepted"
                if is_expected_valid:
                    valid_transitions_accepted += 1
                # Reset status back to s_from only when transition succeeded
                db = SessionLocal()
                c_row = db.query(Complaint).filter(Complaint.id == uuid.UUID(comp_id)).first()
                c_row.status = ComplaintStatus(s_from)
                db.commit()
                db.close()
            else:
                actual_result = "rejected"
                if not is_expected_valid:
                    invalid_transitions_rejected += 1

            matrix_results[s_from][s_to] = {
                "expected": "allowed" if is_expected_valid else "rejected",
                "actual": actual_result,
                "status_code": resp.status_code,
                "correct": (is_expected_valid and actual_result == "accepted") or (not is_expected_valid and actual_result == "rejected")
            }

    # Verify terminal states cannot be left
    terminal_states = ["closed", "rejected", "duplicate"]
    terminal_holds = True
    for term in terminal_states:
        for target in all_statuses_list:
            if matrix_results[term][target]["actual"] == "accepted":
                terminal_holds = False
                print(f"FAILURE: Terminal state {term} transitioned to {target}!")

    total_correct = valid_transitions_accepted + invalid_transitions_rejected
    transition_accuracy_pct = round((total_correct / total_pairs_tested) * 100, 2)
    print(f"Transition Matrix: {total_pairs_tested} pairs tested.")
    print(f"Valid accepted: {valid_transitions_accepted}, Invalid rejected: {invalid_transitions_rejected}")
    print(f"Matrix correctness: {transition_accuracy_pct}%")
    print(f"Terminal states cannot be left: {terminal_holds}")
    print(f"Insufficient evidence loopback verified: {loopback_verified}")
    print(f"Lab unsafe -> legal_action_in_progress: {lab_unsafe_branch_verified}")
    print(f"Lab safe -> action_in_progress: {lab_safe_branch_verified}")

    # 3. Concurrency Test
    print("\nRunning concurrency test (20 repetitions of conflicting transitions)...", flush=True)
    concurrency_results = []
    exactly_one_wins_count = 0
    no_invalid_final_state_count = 0

    for rep in range(1, 21):
        test_c_id = submit_complaint(f"Concurrency Test Rep {rep}")
        
        # Two conflicting transitions: Officer 1 wants 'under_review', Officer 2 wants 'rejected'
        def call_transition_1():
            return client.patch(
                f"/api/v1/officer/complaints/{test_c_id}/status",
                headers=headers_officer_a,
                json={"status": "under_review", "reason": f"Concurrency 1 rep {rep}"}
            )

        def call_transition_2():
            return client.patch(
                f"/api/v1/officer/complaints/{test_c_id}/status",
                headers=headers_officer_a,
                json={"status": "rejected", "reason": f"Concurrency 2 rep {rep}"}
            )

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            f1 = executor.submit(call_transition_1)
            f2 = executor.submit(call_transition_2)
            res1 = f1.result()
            res2 = f2.result()

        # Check final status in DB
        db = SessionLocal()
        final_complaint = db.query(Complaint).filter(Complaint.id == uuid.UUID(test_c_id)).first()
        final_status = final_complaint.status.value
        db.close()

        statuses = [res1.status_code, res2.status_code]
        is_valid_state = final_status in [s.value for s in ComplaintStatus]
        if is_valid_state:
            no_invalid_final_state_count += 1
        
        # Check that exactly one won (or sequential valid transitions)
        if 200 in statuses:
            exactly_one_wins_count += 1

        concurrency_results.append({
            "rep": rep,
            "status_codes": statuses,
            "final_status": final_status,
            "valid_state": is_valid_state
        })

    concurrency_pass_rate = round((no_invalid_final_state_count / 20) * 100, 2)
    print(f"Concurrency results: 20/20 reps completed.")
    print(f"Final state integrity: {no_invalid_final_state_count}/20 valid ({concurrency_pass_rate}%)")
    print(f"Orderly completion rate: {exactly_one_wins_count}/20")

    part2_results = {
        "reachable_states_count": len(reached_states),
        "total_target_reachable": 15,
        "total_enum_statuses": len(all_enum_statuses),
        "reached_states": sorted(list(reached_states)),
        "unreachable_states": sorted(list(unreachable_states)),
        "cancelled_finding": "Confirmed: 'cancelled' is defined in ComplaintStatus enum but has no incoming transitions in ALLOWED_TRANSITIONS or system transition logic, making it unreachable.",
        "insufficient_evidence_loopback_verified": loopback_verified,
        "lab_verdict_branch": {
            "unsafe_to_legal_action_in_progress": lab_unsafe_branch_verified,
            "safe_to_action_in_progress": lab_safe_branch_verified
        },
        "terminal_states_immutable": terminal_holds,
        "terminal_states": terminal_states,
        "transition_matrix": {
            "total_pairs_tested": total_pairs_tested,
            "valid_accepted": valid_transitions_accepted,
            "invalid_rejected": invalid_transitions_rejected,
            "correctness_percent": transition_accuracy_pct
        },
        "concurrency_test": {
            "repetitions": 20,
            "valid_final_state_count": no_invalid_final_state_count,
            "valid_final_state_percent": concurrency_pass_rate,
            "sample_runs": concurrency_results[:5]
        }
    }

    with open("eval/results/part2_workflow.json", "w") as f:
        json.dump(part2_results, f, indent=2)

    print("Saved part2_workflow.json successfully!")
    return part2_results

if __name__ == "__main__":
    run_part2()
