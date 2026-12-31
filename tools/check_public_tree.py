"""Basic staged/tracked-file privacy checks. Does not print matched secrets."""
from pathlib import PurePosixPath
import re
import subprocess
import sys

def git(*args):
    return subprocess.check_output(["git", *args])

def forbidden(path):
    p = PurePosixPath(path)
    return (
        any(part in {"sessions", ".apex-backups", "__pycache__", ".venv"} or part.startswith("web-backup-") for part in p.parts)
        or p.name.startswith(("settings.local.json", ".env"))
        or p.name in {"credentials.json", "secrets.json", ".DS_Store"}
        or p.suffix.lower() in {".csv", ".pcap", ".pcapng", ".pem", ".key", ".p12", ".pfx", ".sqlite", ".sqlite3", ".bak"}
    )

# RFC1918 addresses shown in user-facing documentation are examples only.
example_addresses = {"192.168.1.10", "192.168.1.20"}
private_ipv4 = re.compile(rb"\b(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})\b")
patterns = {
    "absolute personal home path": re.compile(rb"/(?:Users|home)/[A-Za-z0-9_.-]+(?:/|\b)"),
    "possible access token or private key": re.compile(rb"gh[oprsu]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "email address": re.compile(rb"[A-Za-z0-9_.+%-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
}
problems = []
for raw in git("ls-files", "-z").split(b"\0"):
    if not raw:
        continue
    path = raw.decode("utf-8", "replace")
    if forbidden(path):
        problems.append((path, "private file"))
        continue
    # Scan indexed contents, not untracked local files.
    data = git("show", ":" + path)
    if b"\0" in data:
        problems.append((path, "binary requires manual privacy review"))
        continue
    for ip in private_ipv4.findall(data):
        if ip.decode() not in example_addresses:
            problems.append((path, "unexpected private network address"))
            break
    for reason, pattern in patterns.items():
        if pattern.search(data):
            problems.append((path, reason))
if problems:
    for path, reason in sorted(set(problems)):
        print(f"FAIL: {path}: {reason}")
    sys.exit(1)
print("PASS: no obvious private files or sensitive strings in the staged tree.")
