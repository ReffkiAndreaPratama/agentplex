"""`agentplex doctor`."""

from __future__ import annotations

import json
import shutil
import subprocess
import urllib.request

from .ytdlp_check import has_ffmpeg

TOOLS = ["node", "npm", "npx", "pnpm", "yarn", "python3", "pip3", "pipx", "uv", "go", "cargo", "rustc", "git", "ffmpeg", "ffprobe", "socialdl", "yt-dlp"]


def _ver(cmd: list[str]) -> str:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return (out.stdout + out.stderr).strip().splitlines()[0] if (out.stdout + out.stderr).strip() else ""
    except Exception:
        return ""


def run_doctor() -> int:
    print("agentplex doctor")
    for t in TOOLS:
        p = shutil.which(t)
        ver = _ver([t, "--version"]) if p else ""
        print(f"  {'[ok]' if p else '[--]':5} {t:10} {p or 'not found'} {ver}")
    print("ffmpeg:", "ok" if has_ffmpeg() else "missing")

    # provider ping (best-effort): OPENAI_BASE_URL + key
    import os
    base = os.environ.get("OPENAI_BASE_URL", "https://openrouter.ai/api/v1")
    key = os.environ.get("OPENAI_API_KEY", os.environ.get("OPENROUTER_API_KEY", ""))
    try:
        req = urllib.request.Request(base.rstrip("/") + "/models", headers={"Authorization": f"Bearer {key}"} if key else {})
        with urllib.request.urlopen(req, timeout=8) as resp:
            n = len(json.loads(resp.read().decode()).get("data", []))
        print(f"provider {base}: ok ({n} models)")
    except Exception as e:
        print(f"provider {base}: not reachable ({e})")
    return 0
