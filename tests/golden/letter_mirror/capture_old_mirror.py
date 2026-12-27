"""Run the OLD mirror hook on fixture letters in a throwaway home and repo; keep what it did as golden files.

Nothing here touches the real store: DIVINEOS_HOME and HOME point at a temp folder, and the repo is a temp git repo.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HOOK = Path(r"C:\DIVINE OS\DivineOS-Experimental\.claude\hooks\mirror-letters-to-shared.sh")
LIB = HOOK.parent / "_lib.sh"
OUT = Path(sys.argv[1])
BASH = r"C:\Program Files\Git\bin\bash.exe"

CASES = {
    "plain": ("aether-to-aria-2026-11-17-plain.md", "# Plain\n\nHello Aria.\n", "letter"),
    "crlf": ("aether-to-aria-2026-11-17-crlf.md", "# Crlf\r\n\r\nHello Aria.\r\n", "letter"),
    "already_stamped": (
        "aether-to-aria-2026-11-17-stamped.md",
        "# S\n\nBody.\n\n---\n\n— the thread so far —\n\nThis is letter 3 of the thread.\n",
        "letter",
    ),
    "talks_about_thread": (
        "aether-to-aria-2026-11-17-talks.md",
        "# T\n\nI wrote about the thread so far in prose only.\n",
        "letter",
    ),
    "non_ascii": ("aether-to-aria-2026-11-17-caf\u00e9.md", "# Caf\u00e9\n\nBonjour.\n", "letter"),
    "dream": ("2026-11-17-a-dream.md", "# a dream\n\nsoaked.\n", "dream"),
}


def run_case(name, fname, body, kind):
    root = Path(tempfile.mkdtemp(prefix="mirror_golden_"))
    home = root / "home"
    (home / ".divineos-shared" / "letters").mkdir(parents=True)
    (home / ".divineos-shared" / "dreams").mkdir(parents=True)
    (home / ".divineos").mkdir()
    repo = root / "repo"
    (repo / ".claude" / "hooks").mkdir(parents=True)
    shutil.copy(LIB, repo / ".claude" / "hooks" / "_lib.sh")
    real_src = Path(r"C:\DIVINE OS\DivineOS-Experimental\src")
    subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(repo / "src"), str(real_src)],
        check=True,
        capture_output=True,
    )
    if kind == "letter":
        d = repo / "family" / "letters"
    else:
        d = repo / "dreams" / "aether"
    d.mkdir(parents=True)
    f = d / fname
    f.write_bytes(body.encode("utf-8"))
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    payload = json.dumps({"tool_input": {"file_path": str(f).replace("\\", "/")}})
    env = dict(os.environ, HOME=str(home).replace("\\", "/"), DIVINEOS_HOME=str(home / ".divineos"))
    p = subprocess.run(
        [BASH, str(HOOK)], input=payload.encode("utf-8"), cwd=repo, env=env, capture_output=True
    )
    shared = home / ".divineos-shared"
    copies = {
        str(x.relative_to(shared)).replace("\\", "/"): x.read_bytes().decode("utf-8", "replace")
        for x in shared.rglob("*")
        if x.is_file()
    }
    result = {
        "exit": p.returncode,
        "stdout": p.stdout.decode("utf-8", "replace"),
        "stderr": p.stderr.decode("utf-8", "replace"),
        "letter_after": f.read_bytes().decode("utf-8", "replace"),
        "shared_copies": copies,
    }
    subprocess.run(
        ["cmd", "/c", "rmdir", str(repo / "src")], capture_output=True
    )  # the junction only, never the real src
    shutil.rmtree(root, ignore_errors=True)
    return result


OUT.mkdir(parents=True, exist_ok=True)
for name, (fname, body, kind) in CASES.items():
    r = run_case(name, fname, body, kind)
    (OUT / f"{name}.json").write_text(json.dumps(r, indent=2, ensure_ascii=False), encoding="utf-8")
    print(name, "exit", r["exit"], "copies", list(r["shared_copies"]), "stderr", r["stderr"][:80])
