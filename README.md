# agentplex

**Meta-installer & setup orchestrator** for **AI agents** + **OpenAI-compatible providers** + **skill providers**. One CLI; `full` / `light` profiles. 

**`agentplex`** builds on a *verified* registry. It does **NOT** invent package names, does **NOT** provide free tokens, and cannot guarantee every agent/provider/skill.

## Install

```bash
git clone https://github.com/ReffkiAndreaPratama/agentplex.git
cd agentplex
python3 -m venv .venv && . .venv/bin/activate
pip install -e .
agentplex --version
agentplex doctor
```

Requires Python 3.9+. `agentplex` itself has no third-party Python deps. It shells to `node/npm`, `pipx`, `go`, `cargo`, `git`, `ffmpeg`, `socialdl`, `yt-dlp` **only when installing entries that need them**.

## Use

```bash
# discover
agentplex list agents
agentplex list providers
agentplex list skills

# install agent (NOT inventing package names!)
agentplex install openclaw --profile full        # unverified -> stops; verify upstream first
agentplex install gogodot  --profile light       # NOT recognized; stops
AGENTPLEX_ALLOW_UNVERIFIED=1 agentplex install <name>   # only with a real `install` cmd + source

# provider (OpenAI-compatible). FREE = provider free tier; NOT free tokens; YOUR key.
agentplex provider list
agentplex provider use openrouter --key "$OPENROUTER_API_KEY" --model <free-model-id>
agentplex provider use openrouter --key "$KEY" --model "$MODEL" --env .env
agentplex provider use 9router --base-url http://127.0.0.1:20128 --key "$KEY"   # base-url verified by you
agentplex provider use freellm --base-url <URL> --key "$KEY"
agentplex provider use custom --base-url <URL> --key "$KEY" --model <MODEL>
agentplex provider models openrouter --key "$KEY" --free                        # GET /v1/models filter free
agentplex env openrouter

# skills / skill providers
agentplex skill list
agentplex skill install obsidian-mcp --source <repo-or-path>      # NOT verified; needs real Obsidian MCP + your vault
agentplex skill install mcp --source "npx -y @scope/mcp"          # generic MCP
agentplex skill install local-skill --source ./my-skills

# scaffold + check
agentplex new myproject --profile light
agentplex doctor
agentplex registry
```

## `full` vs `light`

- **`full`**: agent + provider + skills + recommended extras (e.g. `ffmpeg` hint). 
- **`light`**: minimal agent + one provider; no extras. `gogodot`/lightweight agents are **`light` slots** (`status=unverified`). 

## Registry (data-driven; **verify!**)

`agentplex/registry.toml`. Entries have `status = verified|unverified`, `install` (null/empty = don't guess), `base_url`, `env_key`, `free`. 

**Do NOT invent** `openclaw` / `hermes` / `gogodot` / `frellm` / `9router` / Obsidian-skill package names. `openclaw`, `hermes`, `gogodot`, `frellm`, `9router`, `obsidian-mcp` are shipped `unverified`. Fill `install` + `status=verified` after checking upstream. `--registry path`. 

## Providers

OpenAI-compatible. Writes `.env`. 

| name | base_url | status | free | key |
|---|---|---|---|---|
| `openrouter` | `https://openrouter.ai/api/v1` | verified | free tier* | `OPENROUTER_API_KEY` + `OPENAI_API_KEY` |
| `openai` | `https://api.openai.com/v1` | verified | no | `OPENAI_API_KEY` |
| `anthropic` | `https://api.anthropic.com` | verified | no | `ANTHROPIC_API_KEY` |
| `9router` | `http://127.0.0.1:20128` (**guess; `--base-url`**) | unverified | maybe | `ROUTER_API_KEY` |
| `freellm` | (unknown; `--base-url`) | unverified | not guaranteed | `FREELLM_API_KEY` |
| `custom` | (required `--base-url`) | verified | no | `CUSTOM_API_KEY` |

`*` free = provider free tier, **not** agentplex giving tokens. **Your own key.** Sets `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `MODEL`. **Free model ids** come from `GET /v1/models`, not guaranteed. 

## Obsidian

**Obsidian is note-taking; not an AI skill provider.** A `skill` needs a real **MCP/plugin** reading **your** vault (`obsidian-mcp`, `unverified`). Vault + permissions are yours.

## Secrets

Never commit `.env`. agentplex `.gitignore`. **No tokens shipped.** 

## Honest limits

- Can't verify names `openclaw`/`hermes`/`gogodot`/`frellm`/`9router`/Obsidian-skill. 
- Can't give free tokens. 
- Can't guarantee every agent+provider+skill. 
- `freellm`/`9router` base-urls unknown; supply. 
- `socialdl-desktop`-style skeletons aside; this `agentplex` is real + tested. 

## License

MIT.
