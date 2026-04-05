# pipeline.py
# Simulates a CI/CD pipeline step that encrypts a sensitive file
# In a real pipeline this would be a YAML file (GitHub Actions / Jenkins)
# but the logic is identical

import subprocess
import sys
import os

def run_step(description: str, command: list) -> bool:
    """
    Runs a pipeline step.
    Returns True if it succeeded, False if it failed.
    Exit code 0 = success, anything else = failure.
    This is how every CI/CD system in the world works.
    """
    print(f"\n{'='*50}")
    print(f"STEP: {description}")
    print(f"{'='*50}")

    result = subprocess.run(command)

    if result.returncode == 0:
        print(f"[✓] PASSED: {description}")
        return True
    else:
        print(f"[✗] FAILED: {description} (exit code {result.returncode})")
        return False


# Set the password via environment variable — no human needed
os.environ["ENCRYPT_PASSWORD"] = "pipeline-secret-123"

steps = [
    (
        "Encrypt config file before deployment",
        ["python", "encryptor.py", "encrypt", "secret.txt", "secret.enc"]
    ),
    (
        "Verify encrypted file exists",
        ["python", "-c", "import os, sys; sys.exit(0) if os.path.exists('secret.enc') else sys.exit(1)"]
    ),
    (
        "Decrypt and verify contents are readable",
        ["python", "encryptor.py", "decrypt", "secret.enc", "pipeline_output.txt"]
    ),
]

print("\n🚀 Starting encryption pipeline...\n")

for description, command in steps:
    success = run_step(description, command)
    if not success:
        print("\n❌ Pipeline failed. Stopping.")
        sys.exit(1)

print("\n✅ Pipeline completed successfully.")
print("Check encryption.log for the full audit trail.")