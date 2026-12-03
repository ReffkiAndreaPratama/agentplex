"""Agent + skill installation."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from .registry import find_agent, find_skill

ALLOW_UNVERIFIED = os.environ.get("AGENTPLEX_ALLOW_UNVERIFIED", "").lower() in ("1", "true", "yes")


def _which(*names: str) -> str | None:
    for n in names:
        p = shutil.which(n)
        if p:
            return p
    return None


def _run(cmd: list[str]) -> int:
    print("+", " ".join(cmd))
    try:
        return subprocess.run(cmd).returncode
    except FileNotFoundError as e:
        print("error: tool not found:", e)
        return 127


def install_agent(name: str, profile: str = "full", dry_run: bool = False, registry: dict | None = None) -> int:
    """Install an agent. profile=full|light. Returns exit code."""
    agent = find_agent(name, registry)
    if agent is None:
        print(f"unknown agent '{name}'. `agentplex list agents`. NOT inventing a package.")
        return 1

    status = agent.get("status", "unverified")
    install_cmd = (agent.get("install") or "").strip()
    kind = agent.get("kind", "unknown")
    homepage = agent.get("homepage", "")

    print(f"agent: {agent.get('label', name)} [{kind}] profile={profile} status={status}")
    if homepage:
        print("homepage:", homepage)
    if agent.get("notes"):
        print("note:", agent["notes"])

    if status != "verified" and not ALLOW_UNVERIFIED:
        print(
            f"agent '{name}' is NOT verified. agentplex will NOT guess a package name.\n"
            f"- Verify upstream{(': ' + homepage) if homepage else ''}.\n"
            f"- Add `install` + `status=\"verified\"` to registry.toml, OR run `agentplex registry`.\n"
            f"- To proceed anyway with a known install cmd set AGENTPLEX_ALLOW_UNVERIFIED=1."
        )
        return 2

    if not install_cmd:
        print(f"no install command for '{name}'. Install manually{(': ' + homepage) if homepage else ''}. NOT inventing.")
        return 0

    # split simple `npm i -g X` / `pipx install X` / `go install X` / `cargo install X`
    cmd = install_cmd.split()
    if dry_run:
        print("dry-run:", " ".join(cmd))
        return 0

    # verify tool exists
    tool = cmd[0]
    if _which(tool) is None:
        print(f"required tool '{tool}' not found. Install it first. NOT inventing.")
        return 3

    rc = _run(cmd)
    if rc == 0 and profile == "full":
        _install_full_extras(kind)
    return rc


def _install_full_extras(kind: str) -> None:
    """Best-effort full profile extras (non-fatal)."""
    # ffmpeg commonly needed; don't fail
    if _which("ffmpeg") is None:
        print("hint: full profile wants ffmpeg. apt install ffmpeg | brew install ffmpeg")


def install_skill(name: str, source: str = "", dry_run: bool = False, registry: dict | None = None, target_dir: str = "skills") -> int:
    """Install a skill provider (MCP/folder/vault ref)."""
    skill = find_skill(name, registry)
    if skill is None:
        print(f"unknown skill '{name}'. `agentplex list skills`. NOT inventing.")
        return 1
    kind = skill.get("kind", "mcp")
    status = skill.get("status", "unverified")
    install_cmd = (skill.get("install") or "").strip()
    notes = skill.get("notes", "")

    print(f"skill: {skill.get('label', name)} [{kind}] status={status}")
    if notes:
        print("note:", notes)

    src = source or install_cmd
    if kind == "vault":
        print("Obsidian is note-taking; provide a real Obsidian MCP/plugin for AI skills. Vault path + permissions are yours.")
        print("vault source:", src or "(none)")
        return 0

    if not src:
        print(f"no source for skill '{name}'. Provide --source repo/path/cmd. NOT inventing.")
        return 0 if status == "verified" else 2

    if status != "verified" and not ALLOW_UNVERIFIED and not source:
        print(f"skill '{name}' unverified + no --source. NOT inventing.")
        return 2

    if dry_run:
        print("dry-run:", src)
        return 0

    # local folder: copy
    if Path(src).exists() and Path(src).is_dir():
        dest = Path(target_dir) / name
        dest.mkdir(parents=True, exist_ok=True)
        # copy contents
        for item in Path(src).iterdir():
            shutil.copy2(item, dest / item.name) if item.is_file() else shutil.copytree(item, dest / item.name, dirs_exist_ok=True)
        print("copied", src, "->", dest)
        return 0

    # git repo
    if src.startswith("http") or src.endswith(".git"):
        if _which("git") is None:
            print("git not found")
            return 3
        dest = Path(target_dir) / name
        dest.mkdir(parents=True, exist_ok=True)
        return _run(["git", "clone", src, str(dest)])

    # NOTE: no `shell=True`. Run a simple argv command only (no shell injection).
    # Only use sources you trust; `agentplex` does not verify arbitrary commands.
    print("running:", src)
    import shlex
    try:
        return subprocess.run(shlex.split(src)).returncode
    except Exception as e:
        print("error:", e)
        return 1
