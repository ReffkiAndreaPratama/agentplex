import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agentplex.registry import (  # noqa: E402
    agents, find_agent, find_provider, find_skill, load_registry, providers, skills,
)
from agentplex.provider import _write_env, set_provider  # noqa: E402
from agentplex.install import install_agent, install_skill  # noqa: E402
from agentplex.scaffold import new_project  # noqa: E402


def reg():
    return load_registry()


def test_registry_loads():
    r = reg()
    assert agents(r) and providers(r) and skills(r)


def test_agents_present():
    r = reg()
    for name in ["openclaw", "hermes", "gogodot", "light", "gosta", "rusta"]:
        assert find_agent(name, r), name
    # openclaw/hermes/gogodot are NOT verified
    assert find_agent("openclaw", r)["status"] == "unverified"
    assert find_agent("gogodot", r)["status"] == "unverified"
    assert find_agent("light", r)["status"] == "verified"
    assert find_agent("gosta", r)["install"].startswith("go install")


def test_providers_present():
    r = reg()
    assert find_provider("openrouter", r)["base_url"] == "https://openrouter.ai/api/v1"
    assert find_provider("openrouter", r)["free"] is True
    assert find_provider("openrouter", r)["status"] == "verified"
    assert find_provider("openai", r)["base_url"] == "https://api.openai.com/v1"
    assert find_provider("anthropic", r)["base_url"] == "https://api.anthropic.com"
    assert find_provider("9router", r)["status"] == "unverified"
    assert find_provider("freellm", r)["status"] == "unverified"
    assert find_provider("frellm", r)["status"] == "unverified"
    assert find_provider("custom", r)["status"] == "verified"


def test_skills_present():
    r = reg()
    assert find_skill("obsidian", r)["kind"] == "vault"
    assert find_skill("obsidian-mcp", r)["status"] == "unverified"
    assert find_skill("mcp", r)["kind"] == "mcp"
    assert find_skill("local-skill", r)["kind"] == "folder"


def test_install_unverified_blocks():
    r = reg()
    assert install_agent("openclaw", registry=r) == 2
    assert install_agent("gogodot", registry=r) == 2
    assert install_agent("hermes", registry=r) == 2
    # unknown agent
    assert install_agent("definitely-not-a-real-agent", registry=r) == 1


def test_install_verified_no_install_cmd():
    r = reg()
    # verified but no install cmd -> no invented package
    assert install_agent("light", registry=r) == 0
    assert install_agent("rusta", registry=r) == 0  # no install cmd for rusta
    assert install_agent("gosta", registry=r, dry_run=True) == 0  # dry-run


def test_skill_install(tmp_path):
    r = reg()
    # unknown skill
    assert install_skill("nope", registry=r) == 1
    # obsidian vault -> honest note, not invented skill provider
    assert install_skill("obsidian", registry=r) == 0
    # unverified obsidian-mcp without source -> blocks
    assert install_skill("obsidian-mcp", registry=r) == 2
    # local skill folder copy
    src = tmp_path / "myskill"
    src.mkdir()
    (src / "SKILL.md").write_text("hello")
    dest = tmp_path / "out"
    rc = install_skill("local-skill", source=str(src), registry=r, target_dir=str(dest))
    assert rc == 0
    assert (dest / "local-skill" / "SKILL.md").exists()


def test_provider_set_openrouter(tmp_path, monkeypatch):
    r = reg()
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    env = tmp_path / ".env"
    rc = set_provider("openrouter", key="secret-key", model="free-model:free", env_path=str(env), registry=r)
    assert rc == 0
    text = env.read_text()
    assert "OPENAI_BASE_URL=https://openrouter.ai/api/v1" in text
    assert "OPENROUTER_API_KEY=secret-key" in text
    assert "OPENAI_API_KEY=secret-key" in text
    assert "MODEL=free-model:free" in text


def test_provider_set_9router_baseurl(tmp_path):
    r = reg()
    env = tmp_path / ".env"
    rc = set_provider("9router", key="k", base_url="http://127.0.0.1:9999", env_path=str(env), registry=r)
    assert rc == 0
    assert "OPENAI_BASE_URL=http://127.0.0.1:9999" in env.read_text()


def test_provider_custom_requires_base_url(tmp_path):
    r = reg()
    env = tmp_path / ".env"
    assert set_provider("custom", key="k", env_path=str(env), registry=r) == 1


def test_provider_frellm_requires_base_url(tmp_path):
    r = reg()
    env = tmp_path / ".env"
    # frellm unverified + no base_url -> not invented
    assert set_provider("frellm", key="k", env_path=str(env), registry=r) == 1


def test_write_env_preserves(tmp_path):
    p = tmp_path / ".env"
    p.write_text("FOO=1\n# comment\nBAR=old\n")
    _write_env(p, {"BAR": "new", "BAZ": "x"})
    t = p.read_text()
    assert "FOO=1" in t and "BAR=new" in t and "BAZ=x" in t


def test_scaffold(tmp_path):
    root = new_project("myapp", base=tmp_path, profile="light")
    assert (root / "README.md").exists()
    assert (root / ".env.example").exists()
    assert (root / "agentplex.toml").exists()
    assert 'profile = "light"' in (root / "agentplex.toml").read_text()
    assert (root / "skills").is_dir()


def test_provider_dry_run(tmp_path):
    r = reg()
    env = tmp_path / ".env"
    rc = set_provider("openrouter", key="k", model="m", env_path=str(env), dry_run=True, registry=r)
    assert rc == 0
    assert not env.exists()
