"""`agentplex sync`, `update`, `uninstall`, `agentplex.lock`. Never syncs secrets."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

LOCK = "agentplex.lock"

# never add secrets to git
GITIGNORE_ADD = [".env", ".env.local", "cookies.txt", "*.key", "secrets/"]


def _run(cmd: list[str], cwd: str | None = None) -> int:
    print("+", " ".join(cmd))
    try:
        return subprocess.run(cmd, cwd=cwd).returncode
    except FileNotFoundError:
        print("tool not found:", cmd[0])
        return 127


def sync(target_dir: str = ".", remote: str | None = None, agent: str = "", provider: str = "", profile: str = "full") -> int:
    root = Path(target_dir)
    root.mkdir(parents=True, exist_ok=True)
    if not (root / ".git").exists():
        _run(["git", "init"], cwd=str(root))
    # write lock
    (root / LOCK).write_text(json.dumps({
        "version": 1, "agent": agent, "provider": provider, "profile": profile,
    }, indent=2) + "\n", encoding="utf-8")
    # ensure secrets ignored
    gi = root / ".gitignore"
    existing = gi.read_text(encoding="utf-8").splitlines() if gi.exists() else []
    for item in GITIGNORE_ADD:
        if item not in existing:
            existing.append(item)
    gi.write_text("\n".join(existing) + "\n", encoding="utf-8")

    if remote:
        _run(["git", "remote", "remove", "origin"], cwd=str(root))
        _run(["git", "remote", "add", "origin", remote], cwd=str(root))
    _run(["git", "add", "-A"], cwd=str(root))
    _run(["git", "-c", "user.name=agentplex", "-c", "user.email=agentplex@localhost", "commit", "-m", "agentplex sync"], cwd=str(root))
    if remote:
        return _run(["git", "push", "origin", "HEAD"], cwd=str(root))
    return 0


def update(agent: str = "", registry: dict | None = None) -> int:
    """Best-effort update of installed agent. NOT inventing package names."""
    if not agent:
        print("update needs <agent>. `agentplex list agents`.")
        return 1
    from .registry import find_agent
    a = find_agent(agent, registry)
    if not a:
        print("unknown agent:", agent)
        return 1
    install_cmd = (a.get("install") or "").strip()
    if a.get("status") != "verified" or not install_cmd:
        print(f"agent '{agent}' unverified/no install; cannot update. NOT inventing.")
        return 2
    # re-run install cmd
    print("re-running install:", install_cmd)
    import shlex
    try:
        return subprocess.run(shlex.split(install_cmd)).returncode
    except FileNotFoundError as e:
        print("tool not found:", e)
        return 127


def uninstall(agent: str = "", registry: dict | None = None, dry_run: bool = False) -> int:
    """Best-effort uninstall. NOT inventing package names."""
    if not agent:
        print("uninstall needs <agent>.")
        return 1
    from .registry import find_agent
    a = find_agent(agent, registry)
    if not a:
        print("unknown agent:", agent)
        return 1
    kind = a.get("kind", "")
    # infer uninstall
    pkg = (a.get("install") or "").split()[-1] if a.get("install") else agent
    cmds = []
    if kind == "node":
        cmds.append(["npm", "uninstall", "-g", pkg])
    elif kind in ("rust",):
        cmds.append(["cargo", "uninstall", pkg])
    elif kind == "go":
        print("go-uninstall: remove binary from GOPATH/bin manually:", pkg)
    elif kind == "python":
        cmds.append(["pipx", "uninstall", pkg])
    else:
        print(f"don't know how to uninstall kind={kind!r}; remove manually. NOT inventing.")
    for cmd in cmds:
        if dry_run:
            print("dry-run:", " ".join(cmd))
        else:
            _run(cmd)
    return 0
