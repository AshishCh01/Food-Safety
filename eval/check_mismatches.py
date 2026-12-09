import json

with open("eval/results/part5_agent_quality.json", "r") as f:
    data = json.load(f)

with open("eval/data/triage_eval_dataset.json", "r") as f:
    gt_raw = json.load(f)
    gt_data = {item["id"]: item for item in gt_raw["complaints"]}

triage = data["5a_triage_agent"]
mismatches = [s for s in triage["sample_details"] if not s["category_match"]]

print(f"Total mismatches: {len(mismatches)}")
for m in mismatches:
    gt = gt_data.get(m["id"], {})
    print(f"\nID: {m['id']}")
    print(f"True Category: {m['true_category']} -> Predicted: {m['pred_category']}")
    print(f"Title: {gt.get('title')}")
    print(f"Business: {gt.get('business_name')}")
    print(f"Desc: {gt.get('description')}")
