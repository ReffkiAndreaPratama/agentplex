"""agentplex CLI."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .doctor import run_doctor
from .install import ALLOW_UNVERIFIED, install_agent, install_skill
from .provider import list_free_models, set_provider
from .registry import agents, find_provider, load_registry, providers, skills
from .scaffold import new_project
from .sync import sync as agent_sync, update as agent_update, uninstall as agent_uninstall


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="agentplex",
        description="Meta-installer for AI agents + free-token providers + skill providers. full/light. "
                    "NOT inventing package names; verify registry. NOT providing tokens.",
    )
    p.add_argument("--version", action="version", version=f"agentplex {__version__}")
    p.add_argument("--registry", default=None, help="path to registry.toml")
    sub = p.add_subparsers(dest="cmd")

    sub.add_parser("list", help="list agents|providers|skills").add_argument("what", choices=["agents", "providers", "skills", "all"], nargs="?", default="all")

    inst = sub.add_parser("install", help="install an agent")
    inst.add_argument("name")
    inst.add_argument("--profile", choices=["full", "light"], default="full")
    inst.add_argument("--dry-run", action="store_true")

    prov = sub.add_parser("provider", help="provider setup")
    psub = prov.add_subparsers(dest="pcmd")
    use = psub.add_parser("use", help="use a provider; writes .env")
    use.add_argument("name")
    use.add_argument("--key", default="")
    use.add_argument("--base-url", default="")
    use.add_argument("--model", default="")
    use.add_argument("--env", default=".env")
    use.add_argument("--dry-run", action="store_true")
    models = psub.add_parser("models", help="list models from GET /v1/models; filter free")
    models.add_argument("name")
    models.add_argument("--key", default="")
    models.add_argument("--base-url", default="")
    models.add_argument("--free", action="store_true")
    psub.add_parser("list", help="list providers")

    sk = sub.add_parser("skill", help="install a skill provider")
    ssub = sk.add_subparsers(dest="scmd")
    sinst = ssub.add_parser("install")
    sinst.add_argument("name")
    sinst.add_argument("--source", default="")
    sinst.add_argument("--target-dir", default="skills")
    sinst.add_argument("--dry-run", action="store_true")
    ssub.add_parser("list")

    sub.add_parser("doctor", help="check tools + provider")

    new = sub.add_parser("new", help="scaffold project")
    new.add_argument("name")
    new.add_argument("--profile", choices=["full", "light"], default="full")

    env = sub.add_parser("env", help="show example env for a provider")
    env.add_argument("name")

    syncp = sub.add_parser("sync", help="git sync config; never syncs secrets")
    syncp.add_argument("--dir", default=".")
    syncp.add_argument("--remote", default="")
    syncp.add_argument("--agent", default="")
    syncp.add_argument("--provider", default="")
    syncp.add_argument("--profile", default="full")
    up = sub.add_parser("update", help="update an agent")
    up.add_argument("name")
    un = sub.add_parser("uninstall", help="uninstall an agent")
    un.add_argument("name")
    un.add_argument("--dry-run", action="store_true")
    sub.add_parser("registry", help="print registry path/info")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    reg = load_registry(args.registry)

    if args.cmd == "list":
        what = args.what
        if what in ("agents", "all"):
            print("AGENTS:")
            for a in agents(reg):
                print(f"  {a['name']:14} [{a.get('status','?')}] {a.get('label','')} profile={a.get('profile','')} install={a.get('install') or '-'}")
        if what in ("providers", "all"):
            print("PROVIDERS:")
            for pr in providers(reg):
                print(f"  {pr['name']:14} [{pr.get('status','?')}] {pr.get('label','')} base={pr.get('base_url') or '-'} free={pr.get('free',False)} env={pr.get('env_key','')}")
        if what in ("skills", "all"):
            print("SKILLS:")
            for s in skills(reg):
                print(f"  {s['name']:14} [{s.get('status','?')}] {s.get('label','')} kind={s.get('kind','')}")
        return 0

    if args.cmd == "install":
        return install_agent(args.name, profile=args.profile, dry_run=args.dry_run, registry=reg)

    if args.cmd == "provider":
        if args.pcmd == "list":
            for pr in providers(reg):
                print(f"  {pr['name']:14} [{pr.get('status','?')}] {pr.get('base_url') or '-'}")
            return 0
        if args.pcmd == "use":
            return set_provider(args.name, key=args.key, base_url=args.base_url, model=args.model, env_path=args.env, dry_run=args.dry_run, registry=reg)
        if args.pcmd == "models":
            prov = find_provider(args.name, reg) or {}
            base = args.base_url or prov.get("base_url", "")
            if not base:
                print("no base_url; pass --base-url. NOT inventing.")
                return 1
            models = list_free_models(base, key=args.key or "")
            for m in models:
                if args.free and not m["free"]:
                    continue
                print(("FREE " if m["free"] else "     ") + m["id"])
            return 0
        return 0

    if args.cmd == "skill":
        if args.scmd == "list":
            for s in skills(reg):
                print(f"  {s['name']:14} [{s.get('status','?')}] {s.get('kind','')}")
            return 0
        if args.scmd == "install":
            return install_skill(args.name, source=args.source, dry_run=args.dry_run, registry=reg, target_dir=args.target_dir)
        return 0

    if args.cmd == "doctor":
        return run_doctor()

    if args.cmd == "new":
        root = new_project(args.name, profile=args.profile)
        print("scaffolded", root)
        return 0

    if args.cmd == "env":
        prov = find_provider(args.name, reg)
        if not prov:
            print("unknown provider. NOT inventing.")
            return 1
        print(f"# provider={args.name}")
        print(f"{prov.get('env_key','CUSTOM_API_KEY')}=<your-key>")
        print(f"OPENAI_BASE_URL={prov.get('base_url') or '<your base-url>'}")
        print(f"OPENAI_API_KEY=<your-key>")
        print(f"MODEL=<model-id>  # free model ids from GET /v1/models; not guaranteed")
        return 0

    if args.cmd == "sync":
        return agent_sync(args.dir, remote=args.remote or None, agent=args.agent, provider=args.provider, profile=args.profile)

    if args.cmd == "update":
        return agent_update(args.name, registry=reg)

    if args.cmd == "uninstall":
        return agent_uninstall(args.name, registry=reg, dry_run=args.dry_run)

    if args.cmd == "registry":
        print("bundled registry: agentplex/registry.toml")
        print("override: --registry path/to/registry.toml")
        print("ALLOW_UNVERIFIED:", ALLOW_UNVERIFIED)
        return 0

    build_parser().print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
