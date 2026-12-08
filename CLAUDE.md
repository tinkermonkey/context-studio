# Context Studio

Context Studio is a local-first application for creating and curating knowledge graphs, and using those graphs for RAG and communication for both humans and agents.

## Architecture

Context Studio is local-first, designed to be packaged as a desktop app and run locally on end-user workstations.

- **Back End:** Python, FastAPI, SQLite (embeddings as BLOB columns, searched by brute-force cosine in numpy), configurable LLM pipelines, remote sync via duckdb & parquet
- **Front End:** React, Vite, Flowbite-React, TanStack Router/Query/Tables/Forms, Tailwind CSS
- **Architecture Pattern:** Hexagonal (ports & adapters) with bounded contexts — see `rearchitecture/` for full design

## Repository Structure

```
/app                # Tauri desktop shell: starts local-server, shows the UI it serves (payload build: #1722)
/brand              # The logo and app icon: SVG sources, the scripts that make every other size (see brand/README.md)
/documentation      # Product documentation
/legacy-server      # REFERENCE ONLY — the previous back-end implementation (frozen)
/local-server       # Python back-end for the desktop app (active greenfield build)
/rearchitecture     # Architecture design documents for the new back-end
/ux                 # React front-end for the desktop app (Vite build)
```

`/app` is the Tauri v2 desktop shell. It starts `local-server/desktop_entry.py`, waits for it to be healthy and navigates its window to the address the server serves the built UI at. See `app/README.md` for how it finds its payload and how to run it.

**Dev builds never use the release app's folders.** A debug build has its own bundle identifier (`com.tinkermonkey.contextstudio.dev`, from `app/src-tauri/dev-identity.conf.json`, merged by `build.rs`), so its app-data, log and cache folders and its single-instance lock are separate from the release app's (`com.tinkermonkey.contextstudio`). Pass the shell's folders to `desktop_entry.py` only through the shell, never a hand-typed release path. `src/identity.rs` checks this at start and in `cargo test`; keep it passing when you touch the identifier, the build script or the folders.

### Important: `legacy-server/` is reference only

**Do not run tests in `legacy-server/`.** Do not modify code there. It exists solely as a functional reference for what the new server needs to implement. Its tests are useful as a reference for expected behavior, but are not part of the active test suite.

**There is no backwards compatibility requirement.** The new server defines new API contracts and a new database schema. Nothing in `legacy-server/` constrains the design of `local-server/`.

## Specialized Sub-Agents

| Agent | Domain | When to Use |
|-------|---------|-------------|
| local-server-engineer | back-end implementation specialist | implementing features, domain entities, adapters, routes, or tests in local-server/ |
| local-server-reviewer | back-end code reviewer | reviewing any local-server/ code after implementation |
| local-server-architect | back-end architecture specialist | designing what to build before implementation begins — new contexts, ports, API contracts |

---

## Core Principles

**IMPORTANT: You MUST follow these principles in all code changes:**

### KISS (Keep It Simple, Stupid)

- Simplicity should be a key goal in design
- Choose straightforward solutions over complex ones whenever possible
- Simple solutions are easier to understand, maintain, and debug

### YAGNI (You Aren't Gonna Need It)

- Avoid building functionality on speculation
- Implement features only when they are needed, not when you anticipate they might be useful in the future

### General Guidelines

- **Do not create documentation files** like implementation reports, design docs, etc. Exception: extraction experiments are recorded as pages under `documentation/extraction/experiments/`, by the rules in its `README.md`.
- Use meaningful variable and function names - **avoid terms like "enhanced", "improved", "optimized"** in names
- **Configuration Management**: This is a desktop app - configuration is managed exclusively through the config.json file. Do not implement environment variable overrides for configuration settings. The .env file may be used for development convenience (e.g., setting CONFIG_PATH), but should not override application configuration.
- **Screenshots**: Save all debugging/review screenshots to `/screenshots/` at the repo root. This directory is gitignored.

---

## Change Management & API Updates

Functionality is built in the back-end first, tested and validated, then the UX is built.

### API Update Workflow

When back-end APIs are added/updated/removed:

1. **Update OpenAPI specs**: Run `/local-server/scripts/update_api_specs.py` to update the `openapi.json` file for both back-end and front-end
2. **Generate front-end types**: Run `npm run generate-types` in the UX directory to update the digested view of the APIs and types
3. **Update hooks and services**: Update the API hooks and services to use the new types
4. **Build UX workflows**: Only after hooks/services are complete, build out user experience and workflows

---

## Working in a worktree-isolated agent

Claude Code's own worktree guard (not this repo) refuses a Bash command it cannot prove stays inside the worktree, and says only that the command was too complex. Commands it accepts:

- one command per call: no `&&`/`;` chains that mix `git` with other tools, no `sleep` then `tail`, no `source .venv/bin/activate` (run `.venv/bin/pytest`, `.venv/bin/python` and the like directly)
- no long heredocs and no `git` inside `$(...)`: write the script or text with the Write tool into the scratchpad and run the file, and capture a git value with its own call
- PR and issue bodies from a file: `gh pr create --body-file <file>` or `gh ... -F body=@<file>`, not an inline `--body`
- waiting for a background process: the Monitor tool with an until-loop, not a `sleep` chain

## Back end and front end

The back end's rules (stack, bounded contexts, databases, Alembic, code structure, setup, pitfalls, tests) are in `local-server/CLAUDE.md`, and the front end's (stack, structure, Heimdall and CSS architecture, layout, forms, tests, visual QA) in `ux/CLAUDE.md`. Claude Code loads each when you work in that folder; read the one for your area before changing anything there, including when you only run commands in it.


## Specialized Sub-Agents

**MANDATORY**: Before implementing, identify which specialist agent applies to your task and consult it via the `Task` tool. Do not proceed with implementation until you have consulted the relevant agent. These agents have deep project-specific context that general knowledge cannot replicate.

| Agent | When to use |
|---|---|
| `context-studio-architect` | Designing new bounded contexts, ports, adapters, or cross-context flows in `local-server/`. |
| `context-studio-guardian` | Enforces `domain/` purity (zero infrastructure imports). Run before merging any backend change. |
| `context-studio-doc-maintainer` | Sync `rearchitecture/` docs, `CLAUDE.md`, `selector-registry.yaml`, and `app-context.md`. |
| `context-studio-data-expert` | Schema, Alembic migrations, repositories, dual-database (`local.db`, `operations.db`). |
| `context-studio-api-expert` | FastAPI routes, Pydantic schemas, OpenAPI contract, exception mapping. |
| `context-studio-frontend-expert` | React/TanStack components, hooks, OpenAPI-generated types, `data-testid` instrumentation. |
| `context-studio-tester` | Runs pytest, Vitest, and Playwright suites. Read-only — never writes tests. |
| `playwright-test-planner` | Produces an E2E test spec at `ux/e2e/documentation/specs/<feature>.md` from a feature description. Refuses to invent selectors. |
| `playwright-test-generator` | Turns an approved planner spec into a `.spec.ts` file under `ux/e2e/tests/`. Validates selector contract before emit. |
| `playwright-test-healer` | Diagnoses a single failing E2E test from a structured report; proposes a minimal draft-PR fix or escalates as a real bug. |

### E2E test development chain

```
Task(subagent_type="playwright-test-planner",   prompt="Plan an E2E test for <feature>: <user flow>")
Task(subagent_type="playwright-test-generator", prompt="Generate the test from ux/e2e/documentation/specs/<feature>.md")
Task(subagent_type="context-studio-tester",     prompt="Run validate-selectors then ux/e2e/tests/<area>/<feature>.spec.ts and report results")
# On failure:
Task(subagent_type="playwright-test-healer",    prompt="Diagnose failing test in ux/e2e/reports/<run_id>.json — categorize and propose a draft PR")
```

## Skills

| Skill | What it does |
|---|---|
| `/context-studio-ux` | **Start here for any UX work.** Covers the Heimdall design system, the reference design prototype (`ux/design/`), the page→component map, CSS layer architecture, and customization rules. Read before touching any frontend code. |
| `/frontend-visual-qa` | Visual QA for a completed frontend page or component: screenshots in both canvas modes, layout composition check, form validation timing, test assertion audit. Run after any new page, drawer, or form. |
| `/context-studio-design` | Generate well-branded UI assets or production components for Context Studio. Contains design tokens, CSS, icons, and visual reference cards. Use when designing new screens or prototypes. |
| `/context-studio-test` | Run test suites — backend (pytest), frontend unit (vitest), E2E (playwright). Accepts `backend`, `unit`, `integration`, `frontend`, `e2e`, `smoke`, `validate`, `all`. |
| `/context-studio-check` | Run all validation gates: domain purity, selector contract, OpenAPI freshness, TypeScript. |

<!-- /generated-agents-section -->
