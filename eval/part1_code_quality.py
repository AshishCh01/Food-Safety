import sys
import os
import subprocess
import json
from pathlib import Path

def run_part1():
    print("=== PART 1: CODE QUALITY ===", flush=True)
    backend_dir = os.path.abspath("Backend")
    eval_results_dir = os.path.abspath("eval/results")
    cov_json_path = os.path.join(eval_results_dir, "coverage.json")

    cmd = [
        os.path.join(backend_dir, "venv", "Scripts", "pytest.exe"),
        "--cov=app",
        f"--cov-report=json:{cov_json_path}",
        "-v",
        "--tb=short"
    ]

    print("Running pytest with coverage...", flush=True)
    proc = subprocess.run(
        cmd,
        cwd=backend_dir,
        capture_output=True,
        text=True
    )

    stdout = proc.stdout
    stderr = proc.stderr
    exit_code = proc.returncode

    # Parse test results
    passed = 0
    failed = 0
    skipped = 0
    failures = []

    for line in stdout.splitlines():
        if " PASSED" in line:
            passed += 1
        elif " FAILED" in line:
            failed += 1
            failures.append(line.strip())
        elif " SKIPPED" in line:
            skipped += 1

    # Read coverage.json
    total_coverage = None
    lowest_5_modules = []
    if os.path.exists(cov_json_path):
        try:
            with open(cov_json_path, "r") as f:
                cov_data = json.load(f)
            total_coverage = cov_data.get("totals", {}).get("percent_covered", 0)
            
            # Extract files
            files_cov = []
            for file_path, file_meta in cov_data.get("files", {}).items():
                # Filter out tests from coverage list
                if "tests" in file_path.replace("\\", "/"):
                    continue
                summary = file_meta.get("summary", {})
                pct = summary.get("percent_covered", 0)
                num_statements = summary.get("num_statements", 0)
                missing = summary.get("missing_lines", 0)
                files_cov.append({
                    "file": file_path,
                    "percent_covered": round(pct, 2),
                    "num_statements": num_statements,
                    "missing_lines": missing
                })
            
            files_cov.sort(key=lambda x: (x["percent_covered"], -x["missing_lines"]))
            lowest_5_modules = files_cov[:5]
        except Exception as e:
            print("Failed to parse coverage.json:", e)

    # CI workflows inspection
    ci_workflows = [
        {
            "file": "check-storage-bucket-privacy.yml",
            "name": "Check storage bucket privacy",
            "triggers": "Daily cron (04:00 UTC) + workflow_dispatch",
            "action": "Runs Backend/scripts/check_storage_bucket_privacy.py against Supabase Storage"
        },
        {
            "file": "cleanup-refresh-sessions.yml",
            "name": "Cleanup expired refresh sessions",
            "triggers": "Daily cron (03:00 UTC) + workflow_dispatch",
            "action": "Runs Backend/scripts/cleanup_refresh_sessions.py to delete expired tokens"
        },
        {
            "file": "deploy-backend.yml",
            "name": "Build and Push Backend to ECR",
            "triggers": "Push to main (Backend/**) + workflow_dispatch",
            "action": "Builds Docker image and pushes to AWS ECR foodsafety-backend (ap-south-1)"
        },
        {
            "file": "deploy-frontend.yml",
            "name": "Deploy Frontend to S3",
            "triggers": "Push to main (Frontend/**) + workflow_dispatch",
            "action": "Runs npm run build and syncs dist/ to AWS S3 bucket"
        }
    ]

    results = {
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "total": passed + failed + skipped,
        "exit_code": exit_code,
        "failures": failures,
        "total_coverage_percent": round(total_coverage, 2) if total_coverage is not None else None,
        "lowest_5_modules": lowest_5_modules,
        "ci_workflows": ci_workflows,
        "ci_runs_tests": False,
        "ci_finding": "CI currently automates Docker builds, S3 deployment, and maintenance cron scripts, but does not run the pytest suite on pull requests or commits."
    }

    with open(os.path.join(eval_results_dir, "part1_code_quality.json"), "w") as f:
        json.dump(results, f, indent=2)

    print(f"Tests: {passed} passed, {failed} failed, {skipped} skipped (Total: {results['total']})")
    print(f"Full-suite line coverage: {results['total_coverage_percent']}%")
    print("5 Lowest-Covered Modules:")
    for mod in lowest_5_modules:
        print(f"  {mod['file']}: {mod['percent_covered']}% (missing {mod['missing_lines']}/{mod['num_statements']} lines)")
    print(f"Results saved to eval/results/part1_code_quality.json")
    return results

if __name__ == "__main__":
    run_part1()
