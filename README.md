<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="brand/svg/lockup-on-dark.svg">
    <img src="brand/svg/lockup-on-light.svg" alt="Context Studio" height="48">
  </picture>
</h1>

A local-first workbench for designing and curating an ontology: the taxonomies, classes, relationship types and individuals that describe a domain. Pipelines, the in-app chat, and agents connected over MCP all suggest changes. Every suggestion waits in one review queue with its rationale and evidence, and what you accept becomes the context that people browse and agents query.

**Agents propose. People decide. The graph becomes everyone's context.**

**→ [Read the field guide](https://tinkermonkey.github.io/context-studio/)** for the idea behind it, a worked example, and a guide to each area of the app with its MCP tools. This README covers getting it running.

## Quick start

You need Python 3.14, Node.js 24, and an Anthropic API key. Anthropic is the only LLM provider: the app sends workspace text to no model aggregator.

1. **Install the back end.**

   ```bash
   cd local-server
   uv venv --seed --python 3.14 .venv   # or, without uv: python3.14 -m venv .venv
   .venv/bin/pip install -r requirements.txt -r requirements-dev.txt
   cp config.example.json config.json
   ```

   The back end runs on Python 3.14 everywhere: the venv, CI (`unit-and-frontend-checks.yml`, `pipeline-quality-tests.yml`), `Dockerfile.agent`, and the mypy settings. mypy checks all of `local-server/` (run `mypy` there; CI runs the same). black targets `py313` (the owner's decision of 2026-11-24), pinned in `local-server/requirements-dev.txt` and checked in CI and the pre-commit hook. `local-server/.python-version` pins it: build the venv with that interpreter, not whatever `python3` is installed (Homebrew's may be newer). `uv python install 3.14` installs one if you have none. `./dev.sh` stops on a venv that runs another version and names the command to rebuild it. The packaged app will ship its own interpreter, so end users never choose one.

   Add your key in Settings once the app is up, or put it in `config.json` as `llm.anthropic_api_key`. The file holds secrets, so git ignores it.

2. **Install the front end.**

   ```bash
   cd ux
   npm install
   ```

3. **Start both servers** from the repo root. `--migrate` creates or upgrades the databases. Without it, the back end refuses to start on a database behind the code and names the command that upgrades it.

   ```bash
   ./dev.sh --migrate
   ```

   The API runs on `:8000` and the UI on `:3100`. Open http://localhost:3100.

4. **Load something to look at.** On the empty Dashboard, choose **Load Demo Dataset › Software Architecture**, or **Create taxonomy** to start your own. Write the taxonomy's **Vision**: agents read it before they propose anything.

From here the field guide's [getting-started path](https://tinkermonkey.github.io/context-studio/#vision) takes you through growing the model from documents and running the review loop.

## Connect an agent (MCP)

The back end serves an MCP server at `http://127.0.0.1:8000/mcp`. Open **Configuration › Integrations** in the app for the token and a ready-to-paste command:

```bash
claude mcp add --transport http context-studio http://127.0.0.1:8000/mcp \
  --header "Authorization: Bearer <token from Configuration › Integrations>"
```

Agents can search and traverse the model, propose changes for review, add and extract sources, start refinement runs and submit claims. The [Agents guide](https://tinkermonkey.github.io/context-studio/#agents) lists all 26 tools.

The token is generated on first start and saved as `mcp.auth_token` in `config.json`. To rotate it, clear the value and restart. The MCP server only starts when `server.host` is a loopback address.

## Where to go next

| To… | Read |
| --- | --- |
| Understand the idea and see a worked example | [Vision](https://tinkermonkey.github.io/context-studio/#vision) |
| Design taxonomies, classes and relationship types | [Schema](https://tinkermonkey.github.io/context-studio/#schema) |
| Keep datasets apart and trace where facts came from | [Data](https://tinkermonkey.github.io/context-studio/#data) |
| Review, apply and revert changes | [Proposals](https://tinkermonkey.github.io/context-studio/#proposals) |
| Triage review notes | [Claims](https://tinkermonkey.github.io/context-studio/#claims) |
| Turn documents into cited facts | [Sources](https://tinkermonkey.github.io/context-studio/#sources) |
| Configure and audit LLM pipelines | [Pipelines](https://tinkermonkey.github.io/context-studio/#pipelines) |
| Explore the graph and ask questions | [Graph & chat](https://tinkermonkey.github.io/context-studio/#explore) |
| See what works today and what's planned | [Where it stands](https://tinkermonkey.github.io/context-studio/#vision) |

## Repository layout

```
/local-server     Python back end: FastAPI, SQLite, Alembic, LLM pipelines, MCP server
/ux               React front end (Vite, TanStack, Heimdall design system)
/documentation    Product documentation, including the field guide's source
/rearchitecture   Design documents for the back end
/app              Tauri desktop shell (starts the server, shows its UI)
/legacy           The previous implementation, frozen, for reference only
```

The back end follows a hexagonal (ports and adapters) design; `domain/` has no infrastructure imports. See [architecture_design.md](rearchitecture/architecture_design.md) and the [ontology workbench proposal](rearchitecture/ontology_workbench_proposal.md). [CLAUDE.md](CLAUDE.md) holds the working conventions for contributors and agents.

## Development

```bash
# Back end (from local-server/)
.venv/bin/pytest tests/unit -q
.venv/bin/python scripts/check_domain_imports.py

# Front end (from ux/)
npm run typecheck
npm test
```

When the API changes, run `local-server/scripts/update_api_specs.py`, then `npm run generate-types` in `ux/`.

### A QA instance from a git worktree

A git worktree has no venv, `node_modules` or databases. One command from the worktree's root runs a full instance of its branch beside the main checkout's servers:

```bash
./dev.sh --worktree --from-workspace   # start; prints the UI and API URLs
./dev.sh --worktree --restart-backend  # after a back-end change: re-migrate the copies, restart
./dev.sh --worktree --stop             # stop both servers, remove the copies and config; keep the links
./dev.sh --worktree --teardown         # --stop, then remove the links: the worktree is done with
```

Starting links `local-server/.venv`, `local-server/.env` and `ux/node_modules` from the main checkout. When the main checkout has no venv it builds one there once, with the Python pinned in `local-server/.python-version` (through `uv` when installed, else `python3.14` on `PATH`), and links it, so worktrees share a single venv; when the main checkout has no `node_modules` or its `package-lock.json` differs it runs `npm ci` in the worktree (about 40 seconds). It checks free disk before each install and stops when there is too little, removing a venv whose install failed. A fresh checkout's first `--setup` or start is slow. It creates the databases in `.qa-instance/` (gitignored) and migrates them: `--from-workspace` snapshots the main checkout's workspace with `sqlite3 .backup`, otherwise they start empty. It writes `.qa-instance/config.json` with the instance's port and `ui_base_url`, with no sync, from the main checkout's `local-server/config.json` under `--from-workspace` (so the instance has the workspace's decision models and LLM settings) and otherwise from the worktree's own, naming the file it used and any other copy that differs, and starts both servers in the background. The ports are 8000+N and 3100+N, N being `--port-offset N` or else the first free of 10, 20, …. The front end's API client and its `/api` proxy both follow `VITE_API_BASE_URL`, so the instance never calls the back end on 8000.

The command needs `git` and `curl`, plus `sqlite3` for `--from-workspace` (`apt install sqlite3` or `brew install sqlite`), and `uv` or `python3.14` (the pinned version) and `npm` when it has to create the venv or run `npm ci`; with neither Python it stops and names what to install. It stops too when the venv it would link runs another Python than the pinned one. Plain `./dev.sh` needs `curl` and `lsof`. It checks for them first and stops with one line naming what is missing and how to install it. The command refuses to run in the main checkout or on a port already in use, and it only ever reads the workspace databases. `./dev.sh --worktree --setup` makes the links alone, which is enough for the unit tests and the E2E harness (`npm run test:e2e` in `ux/`); add `--backend-only` to skip `node_modules` and `npm ci` when only the Python venv is wanted; `--stop` keeps them, so `pytest` and `npm test` still run after it; `--teardown` removes them. Plain `./dev.sh` is unchanged.

The field guide is a single HTML page at [documentation/field-guide/index.html](documentation/field-guide/index.html). A push to `main` that changes it republishes the site.

## Configuration and security

The back end reads `local-server/config.json`, or the file `CONFIG_PATH` names. Without one, it writes the defaults on first start.

An invalid value does not discard the file. The back end logs the field's name and the reason, uses that field's default, and loads everything else (a bad value inside a list sets the whole list aside). A `null` LLM key counts as not set. The key comes from `config.json` only, never from the environment. With no key the app still starts and everything that needs no model works; chat, extraction and the other model features say to set `llm.anthropic_api_key`. A key Anthropic rejects stops model calls with a message saying so; nothing falls back to another provider. The keys of the removed providers (`openai_api_key`, `openrouter_api_key`) are ignored with a warning and dropped the next time the settings are saved. A file that is not valid JSON is the one case that still loads all the defaults.

Only the app's own UI may call the API from a browser. The allowed origins are the origin of `server.ui_base_url` (`http://localhost:3100` by default) plus each entry in `server.cors_origins`. If you open the UI at another origin, such as `http://127.0.0.1:3100` (Vite listens on `localhost` only, so that needs `npm run dev -- --host 127.0.0.1`) or a Tauri build, add that origin to `server.cors_origins`. A `*` entry is ignored. The back end refuses (403) browser requests from any other origin and, while it listens on loopback, requests with a non-local `Host` header.

The back end can also serve the UI itself, with no Vite server. Run `npm run build:desktop` in `ux/` (a build whose API calls are relative to the page's own address), then set `server.ui_dir` in `config.json` to the build folder (`ux/dist`); the desktop entry point sets it from `--ui-dir`. The UI is then at the server's address (`http://127.0.0.1:8000/`), and a client route such as `/settings` loads when opened directly. `/api`, `/mcp`, `/docs` and `/openapi.json` keep their own answers: an unknown path under `/api` or `/mcp` is a 404, never the UI. This is the same origin, so it needs no `cors_origins` entry. A `ui_dir` without an `index.html` stops the server at start-up.

URL sources (Data › Sources, and the MCP source tools) are fetched by the server, so a URL can't be used to reach services behind your firewall: the server refuses an address that is loopback, private, link-local or otherwise not public, whether the URL names it directly, a host name resolves to it, or a redirect leads to it. The one exception is the reference proxy's own address, which serves the Wikipedia pages. To fetch from a server on this machine or your intranet on purpose, set `sources.allow_private_urls` to `true` in `config.json` (default `false`). URL sources also ignore the environment's proxy and certificate settings (`HTTP_PROXY`, `HTTPS_PROXY`, `NO_PROXY`, `SSL_CERT_FILE`, `SSL_CERT_DIR`), because the connection itself checks the address it makes; a proxy or a custom certificate store for them isn't supported.

**Residual risk:** the REST API itself has no login. Anything that can reach the back end's port can read and change the workspace, including other processes on the same machine. Keep `server.host` on a loopback address. The Vite dev server (`npm run dev`, `vite preview`, the QA instances and the E2E stack) also listens on this machine only, so its `/api` proxy is not reachable from your network. Don't pass `--host` or set `server.host` in `ux/vite.config.ts`: Vite rewrites the `Host` header when it proxies, so a LAN-visible dev server would give other machines the whole API, including the endpoint that returns the MCP token. `ux/vite.config.test.ts` fails if the config opens it up.

## Desktop app

`app/` packages the server and the UI as a macOS app for Apple silicon. `app/build_release.sh` builds the app and a DMG. The installed app keeps its workspace in its own app-data folder, and a debug build uses a different one, so a dev run never touches the installed app's workspace. [app/README.md](app/README.md) has the dev run, the payload, signing, the folders, and the measured size and start-up times.

## Status

Active development. The back end is a greenfield rebuild; the front end is built page by page as each capability lands. The field guide's [Where it stands](https://tinkermonkey.github.io/context-studio/#vision) section lists what works today, what's in progress and what's planned, and [#1322](https://github.com/tinkermonkey/context-studio/issues/1322) tracks open work.
