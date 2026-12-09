import subprocess
import os

env = os.environ.copy()
env["PYTHONPATH"] = f"{os.path.abspath('.')};{os.path.abspath('Backend')}"

proc = subprocess.run(
    [
        "Backend\\venv\\Scripts\\pytest.exe",
        "-p", "eval.pytest_patch",
        "--cov=app",
        "--cov-report=json:eval/results/coverage_patched.json",
        "-q",
        "--tb=short"
    ],
    cwd="Backend",
    env=env,
    capture_output=True,
    text=True
)
print("STDOUT tail:\n", "\n".join(proc.stdout.splitlines()[-35:]))
print("STDERR tail:\n", "\n".join(proc.stderr.splitlines()[-35:]))
print("Return code:", proc.returncode)
