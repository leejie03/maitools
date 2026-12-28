"""Write data/status.json from one run of update-data.sh, for the status page.

Input: a TSV file of FILE, RESULT, MESSAGE lines (RESULT is updated, unchanged or kept).
Per data file it keeps the latest result, when the file last downloaded fine (lastOk) and
when its content last changed (changed), carried over from the previous status.json.
"""

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "status.json"


def last_commit(name: str) -> str:
    """When data/NAME was last committed (UTC), or "" if git can't tell."""
    try:
        out = subprocess.run(
            ["git", "log", "-1", "--format=%cd", "--date=format-local:%Y-%m-%dT%H:%M:%SZ", "--", f"data/{name}"],
            cwd=ROOT, capture_output=True, text=True, timeout=20, env={"TZ": "UTC", "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"},
        ).stdout.strip()
        return out
    except (OSError, subprocess.SubprocessError):
        return ""


def main() -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        old = json.loads(OUT.read_text())
    except (OSError, ValueError):
        old = {}
    files = old.get("files", {})
    for line in Path(sys.argv[1]).read_text().splitlines():
        if not line.strip():
            continue
        name, result, message = (line.split("\t") + ["", ""])[:3]
        f = files.get(name, {})
        f["result"] = result
        f["message"] = message
        f["checked"] = now
        if result in ("updated", "unchanged"):
            f["lastOk"] = now
        if result == "updated":
            f["changed"] = now
        elif not f.get("changed"):
            # First record: when the file was last committed (else unknown).
            f["changed"] = last_commit(name)
        files[name] = f
    OUT.write_text(json.dumps({"checked": now, "files": files}, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
