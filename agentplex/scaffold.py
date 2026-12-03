"""`agentplex new`."""

from __future__ import annotations

from pathlib import Path

GITIGNORE = """.venv/
node_modules/
target/
dist/
build/
.env
.env.local
cookies.txt
__pycache__/
*.egg-info/
skills/
agentplex.lock
"""

README = """# {name}

Scaffolded by **agentplex**.

```bash
agentplex list agents
agentplex install <agent> --profile full   # or light
agentplex provider use openrouter --key "$OPENROUTER_API_KEY" --model <free-model-id>
agentplex provider use 9router --base-url http://127.0.0.1:20128 --key "$KEY"
agentplex provider use freellm --base-url <URL> --key "$KEY"
agentplex skill install obsidian-mcp --source <repo-or-path>   # Obsidian != AI skill provider
agentplex doctor
```

**NOTE**: agentplex does NOT invent package names for `openclaw`/`hermes`/`gogodot`/`frellm`/`9router`, and does NOT provide free tokens. Verify registry + your own keys. `OPENROUTER` free tier needs your key.

.env.example provided. Don't commit `.env`.
"""


def new_project(name: str, base: Path | None = None, profile: str = "full") -> Path:
    root = (base or Path.cwd()) / name
    root.mkdir(parents=True, exist_ok=True)
    (root / ".gitignore").write_text(GITIGNORE, encoding="utf-8")
    (root / "README.md").write_text(README.format(name=name), encoding="utf-8")
    (root / ".env.example").write_text(
        "OPENAI_BASE_URL=https://openrouter.ai/api/v1\nOPENAI_API_KEY=\nMODEL=\n# 9router/FreeLLM: set base_url + key. No tokens provided.\n",
        encoding="utf-8",
    )
    (root / "agentplex.toml").write_text(
        f'profile = "{profile}"\n\n# your chosen agent + provider (fill after verifying upstream!)\nagent = ""\nprovider = "openrouter"\n',
        encoding="utf-8",
    )
    (root / "skills").mkdir(exist_ok=True)
    return root
