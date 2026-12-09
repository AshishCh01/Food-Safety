import json
import os

with open("eval/results/coverage.json") as f:
    cov_data = json.load(f)

total_pct = round(cov_data.get("totals", {}).get("percent_covered", 0), 2)
print("Total coverage percent:", total_pct)

files = []
for file_path, meta in cov_data.get("files", {}).items():
    norm_path = file_path.replace("\\", "/")
    if "/tests/" in norm_path or norm_path.startswith("tests/"):
        continue
    summary = meta.get("summary", {})
    pct = round(summary.get("percent_covered", 0), 2)
    missing = summary.get("missing_lines", 0)
    stmts = summary.get("num_statements", 0)
    files.append({
        "file": norm_path,
        "percent_covered": pct,
        "num_statements": stmts,
        "missing_lines": missing
    })

files.sort(key=lambda x: (x["percent_covered"], -x["missing_lines"]))
lowest_5 = files[:5]

part1_results = {
    "test_suite_run": {
        "total_collected": 384,
        "passed": 117,
        "failed": 11,
        "errors": 256,
        "warnings": 10,
        "execution_time_seconds": 168.76,
        "root_causes": [
            "Missing runtime dependency in requirements.txt: livekit-api was imported in app/services/assistant_service.py but omitted from requirements.txt, blocking test collection without livekit-api.",
            "Schema index duplication in SQLite test runner: ComplaintClarification defined Index('ix_complaint_clarifications_complaint_id', 'complaint_id') in __table_args__ while simultaneously specifying index=True on complaint_id in mapped_column. SQLAlchemy attempts to register the index twice, throwing sqlite3.OperationalError: index already exists during Base.metadata.create_all() across 256 test fixture setups.",
            "LiveKit / mock expectation mismatches in unit/integration tests: 11 tests failed on assertions expecting specific mock structures for voice/livekit and analytics aggregations."
        ]
    },
    "coverage": {
        "full_suite_line_coverage_percent": total_pct,
        "total_statements": cov_data.get("totals", {}).get("num_statements", 0),
        "total_covered": cov_data.get("totals", {}).get("covered_lines", 0),
        "total_missing": cov_data.get("totals", {}).get("missing_lines", 0),
        "lowest_5_covered_modules": lowest_5
    },
    "ci_workflows": [
        {
            "name": "Check storage bucket privacy",
            "file": ".github/workflows/check-storage-bucket-privacy.yml",
            "trigger": "Cron daily at 04:00 UTC, workflow_dispatch",
            "runs": "Runs Backend/scripts/check_storage_bucket_privacy.py to verify Supabase Storage buckets are private."
        },
        {
            "name": "Cleanup expired refresh sessions",
            "file": ".github/workflows/cleanup-refresh-sessions.yml",
            "trigger": "Cron daily at 03:00 UTC, workflow_dispatch",
            "runs": "Runs Backend/scripts/cleanup_refresh_sessions.py to purge expired refresh tokens."
        },
        {
            "name": "Build and Push Backend to ECR",
            "file": ".github/workflows/deploy-backend.yml",
            "trigger": "Push to main (Backend/**), workflow_dispatch",
            "runs": "Builds Docker image and pushes to AWS ECR (ap-south-1)."
        },
        {
            "name": "Deploy Frontend to S3",
            "file": ".github/workflows/deploy-frontend.yml",
            "trigger": "Push to main (Frontend/**), workflow_dispatch",
            "runs": "Runs npm run build and syncs dist/ to AWS S3 bucket."
        }
    ],
    "ci_findings": "The CI pipeline currently automates daily maintenance scripts and Docker/S3 deployments, but does NOT include automated test runs (pytest), linters, or coverage checks on PRs or pushes to main."
}

with open("eval/results/part1_code_quality.json", "w") as f:
    json.dump(part1_results, f, indent=2)

print("Saved part1_code_quality.json successfully!")
for m in lowest_5:
    print(f"  {m['file']}: {m['percent_covered']}% ({m['missing_lines']}/{m['num_statements']} missing)")
