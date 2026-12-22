# Context Studio

Context Studio is a local-first workbench for designing and curating an ontology: the taxonomies, classes, relationship types and individuals that describe a domain. It is for people who keep a shared vocabulary for their projects and want the coding agents on those projects to look it up and propose changes to it, with a person reviewing each change, rather than invent their own.

**[Read the field guide](https://tinkermonkey.github.io/context-studio/)** for the idea behind it, a worked example, and a guide to each area of the app and its MCP tools. This README covers getting it running.

[![Context Studio: a local-first workbench for curating an ontology, for people and the agents that work with them](documentation/field-guide/social-card.png)](https://tinkermonkey.github.io/context-studio/)

Pipelines, the in-app chat and agents connected over MCP all suggest changes. Every suggestion waits in one review queue with its rationale and evidence, and what you accept becomes the context that people browse and agents query. The ideas are familiar ones: an ontology in the SKOS and OWL sense, reviewed the way code is reviewed in a pull request, and served to agents over the [Model Context Protocol](https://modelcontextprotocol.io/).

## Install and start

You need Python 3.14, Node.js 24, and an Anthropic API key. Claude runs the pipelines and the chat. The decision model that claim triage and reflection use can run on Cloudflare Workers AI if you give it an account under `decision_models` in `config.json`; without one it falls back to Claude.

```bash
# Back end
cd local-server
uv venv --seed --python 3.14 .venv   # or: python3.14 -m venv .venv
.venv/bin/pip install -c constraints.txt -r requirements.txt -r requirements-dev.txt
cp config.example.json config.json
cd ..

# Front end
(cd ux && npm install)

# Both servers, from the repo root; --migrate creates or upgrades the databases
./dev.sh --migrate
```

The UI runs at http://localhost:3100 and the API on port 8000. Add your key under **Configuration** in the app, or as `llm.anthropic_api_key` in `local-server/config.json` (git ignores the file). The empty Dashboard offers the Software Architecture demo dataset: choose **Load** to have something to look at, **All demo datasets** for the ones meant for developers, or **Create taxonomy** to start your own. `./dev.sh --help` lists its other modes, such as a QA instance from a git worktree (`./dev.sh --worktree --setup` gives the worktree its own venv and `node_modules`, and copies the main checkout's Anthropic key into the worktree's gitignored `config.json`; the venv needs [uv](https://docs.astral.sh/uv/)).

A macOS desktop build packages the server and the UI as one app; [app/README.md](app/README.md) covers it.

## Connect an agent

The back end serves an MCP server at `http://127.0.0.1:8000/mcp`. **Configuration › Integrations** shows the bearer token and a ready-to-paste command:

```bash
claude mcp add --transport http context-studio http://127.0.0.1:8000/mcp \
  --header "Authorization: Bearer <token from Configuration › Integrations>"
```

With the Software Architecture demo loaded, ask Claude Code about it:

```text
> Which consensus protocols are in the software_architecture taxonomy?

  context-studio · search_entities(query="consensus protocol", kinds=["class"])
  context-studio · list_children(id="<Consensus Protocol's id>")
    2 of 2 under Consensus Protocol

  Paxos and Raft are the two kinds of Consensus Protocol; Multi-Paxos is a kind of Paxos.
```

Agents can search and traverse the model, propose changes for review, add and extract sources, ask a taxonomy's advocates for their opinions, and triage claims. The [Agents guide](https://tinkermonkey.github.io/context-studio/#agents) lists all 36 tools.

## Run the server on a shared host

The `Dockerfile` builds the server as a container image: the desktop entry point, the UI (built for the page's own origin, so it works under any hostname), the embedding model and the packages pinned in `local-server/constraints.txt`. A container starts offline, migrates an empty data folder and serves the UI, the REST API and the MCP endpoint at one address. It runs as user 10001, with `/data` (`config.json`, `local.db`, `operations.db`) and `/logs` as its only volumes.

```bash
docker build -t context-studio-server .
docker run -d --name context-studio --restart unless-stopped --network host \
  -v /srv/context-studio/data:/data -v /srv/context-studio/logs:/logs \
  context-studio-server
```

Each release publishes the image, after its smoke test passes, to `ghcr.io/tinkermonkey/context-studio` (linux/amd64) as `X.Y.Z` and `latest`, so a host can `docker pull ghcr.io/tinkermonkey/context-studio:X.Y.Z` instead of building it, and run it with that name in place of `context-studio-server`.

Both folders must be writable by user 10001 (`chown 10001 /srv/context-studio/*`), or start the container with `--user` and a user that owns them. A new data folder gets a `config.json` with a generated MCP token on the first start. To update, run a new container from the new image on the same folders: it migrates the databases to the new schema after copying each one to a `.bak` file beside it. `python3 local-server/scripts/check_server_image.py context-studio-server` runs the checks a release repeats: start-up migrations, the UI, health, the offline embedding model, MCP `tools/list` with the token, the Host guard, the volumes, a restart and a clean stop.

### Behind a proxy or tunnel

The server listens on port 8765 of `127.0.0.1` and `::1` only, and the REST API has no login, so a published port (`-p 8765:8765`) cannot reach it and is not what you want. Run the container with `--network host` and put a proxy or tunnel on the same host that forwards to `http://127.0.0.1:8765`. Three things must match for requests that arrive under a public name:

- **The Host header.** The request guard refuses any `Host` that is not a loopback name (`127.0.0.1`, `localhost`, `::1`) with `403 {"detail": "Host is not a local address."}`, for every path including `/mcp`. A proxy forwards the public name by default, so make it send `Host: 127.0.0.1:8765` (or `localhost`): Cloudflare Tunnel's `httpHostHeader: 127.0.0.1:8765` under the route's `originRequest`, nginx's `proxy_set_header Host 127.0.0.1:8765;`, Caddy's `header_up Host 127.0.0.1:8765`.
- **`ui_base_url`.** A browser sends the page's `Origin` with every write, and the guard allows only the origin of `server.ui_base_url` (default `http://localhost:3100`), the ones in `server.cors_origins`, and the address the request names in its `Host`, which behind a proxy is the loopback one. Without the public origin the UI loads and every save answers `403 {"detail": "Origin is not allowed."}`. Set it in `/data/config.json` to the address people open, such as `"server": {"ui_base_url": "https://studio.example.com"}`, and restart the container. The MCP tools use it for the page links they give agents. The UI's own Configuration page can't do this: its saves are the writes that get refused.
- **The MCP token.** `mcp.auth_token` in `/data/config.json` is the bearer token every MCP request needs (`/mcp` and `/mcp/`, 401 without it). It is generated on the first start and kept across restarts and image updates. Give an agent the public address and the token:

  ```bash
  claude mcp add --transport http context-studio https://studio.example.com/mcp \
    --header "Authorization: Bearer <mcp.auth_token>"
  ```

### What the REST API exposes

Anything that can send a request to the port can read and change the whole workspace, with no login: taxonomies, proposals, sources, pipeline runs and the chat. It can also change `config.json` through `/api/v1/admin/configuration` (keys come back masked, but a new one can be set, and runs spend the Anthropic key), and `GET /api/v1/admin/mcp` returns the MCP token, so reaching the UI is reaching MCP. The bearer token protects `/mcp` alone. So the whole public name that serves the UI must sit behind an access policy that you control (Cloudflare Access, a VPN, mutual TLS). If agents reach MCP from places that policy excludes, give `/mcp` its own route that forwards only that path, and leave `/api` and the UI behind the policy.

## Learn more

| To… | Read |
| --- | --- |
| Understand the idea, follow a worked example, see what works today | [Vision](https://tinkermonkey.github.io/context-studio/#vision) |
| Design taxonomies, classes, relationship types, litmus tests and mappings | [Schema](https://tinkermonkey.github.io/context-studio/#schema) |
| Keep datasets apart and trace where facts came from | [Data](https://tinkermonkey.github.io/context-studio/#data) |
| Review, amend, apply and revert changes; ask advocates | [Proposals](https://tinkermonkey.github.io/context-studio/#proposals) |
| Triage review notes | [Claims](https://tinkermonkey.github.io/context-studio/#claims) |
| Turn documents into cited facts | [Sources](https://tinkermonkey.github.io/context-studio/#sources) |
| Configure, benchmark and audit the LLM pipelines | [Pipelines](https://tinkermonkey.github.io/context-studio/#pipelines) |
| Explore the graph and ask questions | [Graph & chat](https://tinkermonkey.github.io/context-studio/#explore) |
| Connect Claude Code and client projects | [Agents (MCP)](https://tinkermonkey.github.io/context-studio/#agents) |

The back-end design is in [architecture_design.md](rearchitecture/architecture_design.md) and the [ontology workbench proposal](rearchitecture/ontology_workbench_proposal.md).

## Security

Context Studio keeps everything in SQLite files on your machine. It can export logs and traces over OpenTelemetry, but `config.example.json` leaves that off; to send them to your own collector, set `telemetry.enabled` to `true` and point the `otlp_endpoint_*` values at it. The REST API has no login: anything that can reach the back end's port can read and change the workspace, so keep `server.host` on a loopback address. A shared host that serves it through a proxy or tunnel needs an access policy in front of the whole UI hostname: [Run the server on a shared host](#run-the-server-on-a-shared-host). The Vite dev server listens on this machine only; don't pass it `--host`, because its `/api` proxy would hand the whole API, MCP token included, to your network. The MCP server starts only on a loopback host and needs its bearer token. Only the app's own UI may call the API from a browser; add another origin to `server.cors_origins` if you open the UI elsewhere. URL sources refuse private and loopback addresses unless `sources.allow_private_urls` is on. The back end reads `local-server/config.json`; an invalid value is logged and replaced by its default rather than discarding the file.

## Contributing

Issues and pull requests are welcome at [tinkermonkey/context-studio](https://github.com/tinkermonkey/context-studio/issues). [CLAUDE.md](CLAUDE.md) and the area files it points to (`local-server/CLAUDE.md`, `ux/CLAUDE.md`) hold the working conventions for people and agents. The back end follows a hexagonal (ports and adapters) design, and `domain/` has no infrastructure imports. Before a pull request:

```bash
# from local-server/
.venv/bin/pytest tests/unit -q
.venv/bin/python scripts/check_domain_imports.py

# from ux/
npm run typecheck
npm test
```

When the API changes, run `local-server/scripts/update_api_specs.py`, then `npm run generate-types` in `ux/`. The field guide is one HTML page, [documentation/field-guide/index.html](documentation/field-guide/index.html); a push to `main` that changes it republishes the site.

## License

[MIT](LICENSE).
