"""Static security and secret-hygiene verification script for OpsTwin AI."""

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]

SECRET_PATTERNS = [
    ("Google/Gemini API Key", re.compile(r"AIza[0-9A-Za-z\-_]{30,}")),
    ("OpenAI-style Secret Key", re.compile(r"sk-[0-9A-Za-z\-_]{24,}")),
    ("Private Key Header", re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]

DANGEROUS_PATTERNS = [
    ("subprocess shell=True", re.compile(r"subprocess\.\w+\([^)]*shell\s*=\s*True")),
    ("os.system call", re.compile(r"\bos\.system\(")),
    ("eval() call", re.compile(r"\beval\(")),
]

SCAN_DIRS = ["backend/app", "lab_services", "frontend/src", "scripts"]


def main() -> int:
    issues: list[str] = []
    files_scanned = 0

    for rel_dir in SCAN_DIRS:
        base = ROOT / rel_dir
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or path.suffix not in {".py", ".ts", ".tsx", ".js", ".mjs"}:
                continue
            if path.name == "security_check.py":
                continue
            files_scanned += 1
            text = path.read_text(encoding="utf-8", errors="ignore")
            for label, pat in SECRET_PATTERNS + DANGEROUS_PATTERNS:
                if pat.search(text):
                    issues.append(f"{label} matched in {path.relative_to(ROOT)}")

    env_file = ROOT / ".env"
    if env_file.exists():
        print("Note: .env exists locally (ignored by .gitignore).")

    print(f"Scanned {files_scanned} source files.")
    if issues:
        for item in issues:
            print(f"[FAIL] {item}")
        return 1
    print("[PASS] Zero hardcoded secrets or dangerous shell/eval patterns detected.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
