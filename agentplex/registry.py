"""Registry loader."""

from __future__ import annotations

import tomllib
from importlib.resources import files
from pathlib import Path

_default_registry = None


def load_registry(path: str | None = None) -> dict:
    if path:
        p = Path(path)
        if p.is_dir():
            p = p / "registry.toml"
        with open(p, "rb") as f:
            return tomllib.load(f)
    global _default_registry
    if _default_registry is None:
        try:
            raw = files("agentplex").joinpath("registry.toml").read_bytes()
        except Exception:
            raw = Path(__file__).with_name("registry.toml").read_bytes()
        _default_registry = tomllib.loads(raw.decode("utf-8"))
    return _default_registry


def agents(registry: dict | None = None) -> list:
    return (registry or load_registry()).get("agent", [])


def providers(registry: dict | None = None) -> list:
    return (registry or load_registry()).get("provider", [])


def skills(registry: dict | None = None) -> list:
    return (registry or load_registry()).get("skill", [])


def find_agent(name: str, registry: dict | None = None) -> dict | None:
    name = name.lower()
    for a in agents(registry):
        if a.get("name", "").lower() == name:
            return a
    return None


def find_provider(name: str, registry: dict | None = None) -> dict | None:
    name = name.lower()
    for p in providers(registry):
        if p.get("name", "").lower() == name:
            return p
    return None


def find_skill(name: str, registry: dict | None = None) -> dict | None:
    name = name.lower()
    for s in skills(registry):
        if s.get("name", "").lower() == name:
            return s
    return None
