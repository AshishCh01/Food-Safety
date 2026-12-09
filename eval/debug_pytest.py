import subprocess
import os

proc = subprocess.run(
    ["Backend\\venv\\Scripts\\pytest.exe", "--tb=short"],
    cwd="Backend",
    capture_output=True,
    text=True
)
print("STDOUT:\n", proc.stdout)
print("STDERR:\n", proc.stderr)
print("Return code:", proc.returncode)
