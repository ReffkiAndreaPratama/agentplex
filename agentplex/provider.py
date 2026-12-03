"""Provider setup. Writes `.env`. FREE = provider free tier; NOT free tokens; YOUR key."""

from __future__ import annotations

import os
from pathlib import Path

from .registry import find_provider


def set_provider(
    name: str,
    key: str = "",
    base_url: str = "",
    model: str = "",
    env_path: str = ".env",
    dry_run: bool = False,
    registry: dict | None = None,
) -> int:
    provider = find_provider(name, registry)
    if provider is None:
        print(f"unknown provider '{name}'. `agentplex list providers`. NOT inventing.")
        return 1

    status = provider.get("status", "unverified")
    url = base_url or provider.get("base_url", "")
    env_key = provider.get("env_key", "CUSTOM_API_KEY")
    also = provider.get("also_set", []) or []
    model = model or provider.get("model", "")
    key_url = provider.get("key_url", "")
    notes = provider.get("notes", "")

    print(f"provider: {provider.get('label', name)} status={status} free={provider.get('free', False)}")
    if notes:
        print("note:", notes)

    if name == "custom" and not url:
        print("custom provider requires --base-url. NOT inventing.")
        return 1
    if not url:
        print(f"base_url unknown for '{name}'. Pass --base-url. NOT inventing.")
        return 1
    if provider.get("free"):
        print("NOTE: 'free' = provider free tier. You still need YOUR OWN key. agentplex does NOT provide tokens.")
    if key_url:
        print("get key:", key_url)

    # build env updates
    updates: dict[str, str] = {}
    updates[env_key] = key or os.environ.get(env_key, "")
    if not updates[env_key]:
        print(f"no key provided; set {env_key} or pass --key. agentplex does NOT invent keys.")
    for a in also:
        if a == "OPENAI_API_KEY":
            updates["OPENAI_API_KEY"] = key or os.environ.get("OPENAI_API_KEY", updates[env_key])
        elif a == "OPENAI_BASE_URL":
            updates["OPENAI_BASE_URL"] = url
        elif a == "ANTHROPIC_AUTH_TOKEN":
            updates["ANTHROPIC_AUTH_TOKEN"] = key or updates[env_key]
        elif a == "ANTHROPIC_BASE_URL":
            updates["ANTHROPIC_BASE_URL"] = url
        elif a == a.upper():
            updates[a] = key or updates.get(env_key, "")
    # canonical
    updates.setdefault("OPENAI_BASE_URL", url)
    if model:
        updates["MODEL"] = model
        updates["OPENAI_MODEL"] = model

    # don't write empty secrets
    updates = {k: v for k, v in updates.items() if v != "" or k.endswith("BASE_URL")}

    if dry_run:
        print("dry-run .env updates:", {k: ("***" if "KEY" in k or "TOKEN" in k else v) for k, v in updates.items()})
        return 0

    _write_env(Path(env_path), updates)
    print("wrote", env_path, "keys:", ", ".join(sorted(updates)))
    print("remember: do NOT commit secrets. .env in .gitignore.")
    return 0


def _write_env(path: Path, updates: dict) -> None:
    existing: dict[str, str] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.strip().startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            existing[k.strip()] = v.strip().strip('"').strip("'")
    existing.update(updates)
    lines = [f"{k}={v}" for k, v in existing.items()]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def list_free_models(base_url: str, key: str = "", timeout: int = 10) -> list:
    """GET {base_url}/models and filter free (best-effort). NOT guaranteed."""
    import json
    import urllib.request

    url = base_url.rstrip("/") + "/models"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}"} if key else {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode())
    except Exception as e:
        print("could not fetch /models:", e)
        return []
    models = data.get("data", data if isinstance(data, list) else [])
    out = []
    for m in models:
        mid = m.get("id", m.get("name", "")) if isinstance(m, dict) else str(m)
        pricing = m.get("pricing", {}) if isinstance(m, dict) else {}
        is_free = (
            mid.endswith(":free")
            or str(pricing.get("prompt", "")) in ("0", "0.0")
            or str(pricing.get("completion", "")) in ("0", "0.0")
            or (isinstance(m, dict) and m.get("free") is True)
        )
        if is_free or True:  # return all; caller filters
            out.append({"id": mid, "free": is_free})
    return out
