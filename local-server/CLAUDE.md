# local-server: back-end guide

Claude Code loads this file when you work in `local-server/`. The repo-wide rules are in the root `CLAUDE.md`.

The new back-end uses a **hexagonal (ports & adapters) architecture** organized around bounded contexts. See `rearchitecture/architecture_design.md` for the full design.

## Technology Stack

- **Language**: Python 3.14 (pinned in `local-server/.python-version`)
- **Web Server**: uvicorn
- **API Framework**: FastAPI
- **Database**: SQLite. Embeddings are float32 BLOB columns on `ontology_entities`, searched by brute-force cosine in numpy (`schema_vector_index.py`, `individual_vector_index.py`). No SQLite extension is loaded
- **Schema Migrations**: Alembic (autogenerate from SQLAlchemy models)
- **Data Validation**: Pydantic (in adapter layer only — domain entities use dataclasses)
- **Test Framework**: pytest

## Bounded Contexts

The back-end is organized into bounded contexts, each owning its domain entities, ports, and use cases:

1. **Ontology Management** — taxonomies, concept schemes, classes, relationships, property definitions
2. **Graph Analysis** — in-memory graph construction, traversal, SPARQL, network metrics
3. **Knowledge Extraction** — RAG pipeline, NLP processing, external knowledge enrichment
4. **LLM Pipeline Management** — pipeline configurations and execution tracking
5. **Version Control & Collaboration** — change events, change proposals (review and apply), revert, sync
6. **System Administration** — health, background tasks, configuration
7. **Mappings** — mappings between taxonomies: typed, ordered rules that read one taxonomy as another (stored, reviewed and checked here; run by clients)
8. **Advocacy** — advocates (reusable personas that each speak for one constituent of a taxonomy, versioned with a digest of their persona, each version kept), the panel of advocates each taxonomy has, and their opinions on proposals (stale once the operation or the advocate changes); the `advocate_review` pipeline asks a panel's advocates for their opinions on a proposal and records them
9. **Litmus** — litmus tests: yes/no questions a taxonomy keeps to tell apart classes extraction confuses, each attached to the classes, predicates, individuals or relationships it tells apart (toward or away) and carrying examples (snippet, expected answer, reason); created and changed only through proposals, kept only once measured reliable, and advisory in v1 (they never retype anything); the `litmus_drafting` pipeline drafts tests for confusable class pairs, measures them on gold and proposes the kept ones

## Database Files

- **`local.db`**: Primary workspace database (Alembic-managed)
  - `ontology_entities` — unified table for taxonomies, concept schemes, and classes (discriminated by `node_type`)
  - `relationships` — typed, directed edges between ontology entities
  - `property_definitions` — defined relationship types (object properties)
  - `change_events` — audit trail of all entity changes

- **`operations.db`**: Operational database (Alembic-managed)
  - `pipeline_configurations` — LLM pipeline configurations
  - `pipeline_executions` — execution records and LLM traceability logs
  - Background task management

- **`reference_api_cache.db`**: Cached responses from external knowledge sources (no migrations — can be dropped and rebuilt)

- **`reference.db`**: A path in `config.json` (`reference.reference_db_path`) that the server never opens. Only `scripts/import_reference_data.py` creates it (no migrations — can be dropped and rebuilt). Live reference lookups go through the sources in `adapters/reference/` and `reference_api_cache.db`

The SQLite databases that hold embeddings keep them as plain BLOB columns; similarity search is computed in numpy, not by SQLite.

## Schema Management

Schema changes are managed with **Alembic**. The SQLAlchemy ORM models in `adapters/persistence/sqlite/models.py` are the source of truth for the schema.

Alembic is configured under `adapters/persistence/sqlite/` with separate environments for `local.db` and `operations.db`:

To make a schema change for **`local.db`**:
1. Edit the ORM model in `adapters/persistence/sqlite/models.py`
2. Run `alembic --config adapters/persistence/sqlite/alembic.ini revision --autogenerate --version-path adapters/persistence/sqlite/versions -m "description of change"`
3. Review the generated script in `adapters/persistence/sqlite/versions/` and add `if_not_exists=True` to each `op.create_index` and `if_exists=True` to each `op.drop_index` (autogenerate leaves them out; `tests/unit/test_migration_index_operations.py` fails without them), then run `alembic --config adapters/persistence/sqlite/alembic.ini upgrade head`
4. To roll back: `alembic --config adapters/persistence/sqlite/alembic.ini downgrade -1`

To make a schema change for **`operations.db`** (when models are implemented):
1. Edit the ORM model in `adapters/persistence/sqlite/operations/models.py`
2. Run `alembic --config adapters/persistence/sqlite/alembic.ini -x db=operations revision --autogenerate --version-path adapters/persistence/sqlite/operations/versions -m "description of change"`
3. Review the generated script in `adapters/persistence/sqlite/operations/versions/` and add the same `if_not_exists` / `if_exists` to its index operations, then run `alembic --config adapters/persistence/sqlite/alembic.ini -x db=operations upgrade head`
4. To roll back: `alembic --config adapters/persistence/sqlite/alembic.ini -x db=operations downgrade -1`

Alternatively, use the helper script:
```bash
# For local.db
python scripts/run_migrations.py local upgrade head

# For operations.db
python scripts/run_migrations.py operations upgrade head

# For both
python scripts/run_migrations.py all upgrade head
```

`python app.py` checks both databases against head and refuses to start when one is behind, naming the command above; it never migrates a developer's database. The desktop entry (`desktop_entry.py`) upgrades its databases, after a backup, before the server starts. A request that hits a missing table or column answers with a 500 that says the schema is behind and how to upgrade it (`adapters/web/database_errors.py`).

`tests/integration/test_migrations_match_models.py` migrates empty databases to head and fails when autogenerate would find a difference, so a model change without its migration fails CI. It also checks, by name, that every expression index in the models (an `Index` on `text(...)`, such as `json_extract(...)`) exists at head, because autogenerate can't see those.

**Start every migration from autogenerate; don't hand-write what it can generate.** Hand-write only what autogenerate can't see or express, inside the generated script: an expression index (declare it in the model too, and give `op.create_index` `if_not_exists=True` and the downgrade's `op.drop_index` `if_exists=True`), and data changes such as a backfill. Leave a one-line comment in the migration saying why it is hand-written. Autogenerate is configured for SQLite (`render_as_batch` in `env.py`, `migration_options.py`, constraint names in `naming.py`): it renders every alter in `batch_alter_table` (SQLite copies the table, so constraints and NOT NULL change), the models' unique and foreign key constraints get conventional names (give a new `UniqueConstraint`/`ForeignKey` no name of your own unless you need one) so a later migration can drop them by name, and `UtcDateTime` is rendered as `sa.DateTime(timezone=True)` so a migration imports no app code. Autogenerate can't see what the table holds, so by hand: a new `nullable=False` column on a table that has rows is added nullable, backfilled, then altered to NOT NULL in a second batch step (or given a `server_default`); and any data move is yours to write. Check the generated script against the models by running `tests/integration/test_migrations_match_models.py`. The `--version-path` flag is required when using multiple `version_locations` to specify which directory receives the generated migration script.

## Code Structure

```text
/local-server/
├── app.py                          # FastAPI app, lifespan, composition root (adapter wiring)
├── config.py                       # Configuration loading from config.json
├── desktop_entry.py                # Desktop start-up from the user's app-data folders (config, databases, logs, migrations)
├── domain/                         # THE CORE — zero infrastructure imports
│   ├── ontology/                   # entities.py, value_objects.py, services.py, events.py, ports.py
│   ├── graph/                      # entities.py, services.py, ports.py
│   ├── extraction/                 # entities.py, services.py, ports.py
│   ├── pipeline/                   # entities.py, services.py, ports.py
│   ├── versioning/                 # entities.py, services.py, ports.py
│   └── admin/                      # entities.py, services.py, ports.py
├── adapters/
│   ├── persistence/sqlite/         # SQLAlchemy models, repository implementations, Alembic
│   │   ├── alembic.ini             # Alembic configuration for both databases
│   │   ├── env.py                  # Alembic environment for local.db
│   │   ├── migration_options.py    # Autogenerate rendering for SQLite (UtcDateTime as DateTime)
│   │   ├── naming.py               # Constraint naming convention for both databases' metadata
│   │   ├── script.py.mako          # Alembic migration template
│   │   ├── models.py               # SQLAlchemy ORM models (source of truth for local.db schema)
│   │   ├── versions/               # Auto-generated Alembic migration scripts for local.db
│   │   ├── operations/             # Separate environment for operations.db
│   │   │   ├── env.py              # Alembic environment for operations.db
│   │   │   ├── models.py           # SQLAlchemy ORM models for operations.db
│   │   │   └── versions/           # Auto-generated Alembic migration scripts for operations.db
│   │   ├── ontology_repo.py        # Repository implementation for ontology context
│   │   ├── change_repo.py          # Repository implementation for versioning context
│   │   └── pipeline_repo.py        # Repository implementation for pipeline context
│   ├── embedding/                  # ONNX embedding adapter (onnxruntime + tokenizers, no PyTorch)
│   ├── llm/                        # Anthropic provider and chat model, provider router (Anthropic is the only LLM provider)
│   ├── nlp/                        # spaCy processor adapter
│   ├── reference/                  # ConceptNet, DBpedia, Wikidata, schema.org adapters
│   ├── sync/                       # S3 and DuckDB sync adapters
│   └── web/                        # FastAPI routes and Pydantic schemas (per context)
├── tests/
│   ├── unit/                       # Domain logic tests — no I/O, no DB, run in seconds
│   ├── integration/                # Adapter tests with real SQLite
│   ├── e2e/                        # Full-stack tests with real external services
│   └── performance/
├── documentation/
│   └── claudes_thoughts/           # Claude's notes and analysis
├── scripts/
│   ├── check_domain_imports.py     # Verify domain/ has no infrastructure imports
│   ├── run_migrations.py           # Helper to run migrations for both databases
│   ├── check_server_image.py       # Run a built server image (/Dockerfile) and check what a release repeats
│   └── update_api_specs.py
└── utils/
    └── logger.py
```

## Setup & Running

All Python work — virtual environment, dependency installation, running the server, and running tests — happens inside `/local-server/`. Never run Python commands from the repo root.

```bash
cd local-server
uv venv --seed --python 3.14 .venv   # or: python3.14 -m venv .venv
source .venv/bin/activate
pip install -c constraints.txt -r requirements.txt -r requirements-dev.txt
python app.py
```

- The `.venv` directory lives at `local-server/.venv` and is gitignored. It must run the Python pinned in `local-server/.python-version` (3.14), not whatever `python3` is installed; `./dev.sh` refuses a venv on another version
- `requirements-dev.txt` holds `pytest`, `pytest-asyncio`, `black` and `mypy`; the tests need it
- `constraints.txt` pins every package, direct and transitive, to the version CI runs the tests on and the desktop payload ships (`-c constraints.txt` on the install, as above). Change a requirement, then run `scripts/refresh_constraints.sh --keep` to re-pin it; `scripts/refresh_constraints.sh` alone moves everything to today's releases (see `app/README.md`). `tests/unit/test_requirements_runtime.py` fails on a requirement the file doesn't pin, but not on a package a new requirement or extra pulls in, so re-pin after every requirement change
- Format with `black` (the version pinned in `requirements-dev.txt`; settings in `pyproject.toml`) from `local-server/`, on the files you touched: `black <files>`. CI runs `black --check .` and fails on any file black would change. The repo uses no other formatter or linter: don't run `ruff format` or another tool, which rewrites unrelated files
- Type-check with `mypy` from `local-server/` (venv active). `mypy.ini` sets `files = .`, so it checks the whole tree (`domain/`, `adapters/`, `experiments/`, `scripts/`, `tests/`) in about two minutes; CI runs the same command and fails on any error. Fix the type; where a `# type: ignore[code]` is unavoidable, add a one-line reason
- Server logs are at `local-server/logs/context_studio.log`

**From a git worktree**, don't hand-link the venv, copy databases or edit config. Run a QA instance of the branch with `./dev.sh --worktree --from-workspace` from the worktree root (with no `local.db` in the main checkout it stops and says so; plain `./dev.sh --worktree` starts on fresh databases). It prints the UI and API URLs (ports 8000+N and 3100+N; pick N with `--port-offset N`). A start that fails removes `.qa-instance/` again. After a back-end change run `./dev.sh --worktree --restart-backend`, and when done with the instance `./dev.sh --worktree --stop`, which removes the database copies and the generated config but keeps the venv, `.env` and `node_modules`, so tests still run. `./dev.sh --worktree --teardown` also removes what setup made; use it when the worktree is finished. `./dev.sh --worktree --setup` is enough for the tests and the E2E harness. It gives the worktree **its own** `local-server/.venv` (never the main checkout's: a `uv pip install` here changes nothing outside the worktree): uv's managed Python at the version in `.python-version`, then `requirements.txt` and `requirements-dev.txt` under `constraints.txt`, about 1 GB; on a venv it already has, `--setup` installs the requirements again (a no-op when they match), so a rebase onto new requirements is picked up. A worktree that still has the link an older `--setup` made gets it replaced by its own venv on the next `--setup`. It copies the main checkout's Anthropic key into the worktree's own gitignored `local-server/config.json` (created with only that key when absent, a blank key filled, a key already set kept; never printed, and nothing is written unless git ignores the file), so the paid benchmark scripts (`--spend`) run there; with no key in the main checkout it says so, and `CONFIG_PATH` can point a command at another config. It links `.env` from the main checkout, says whether `ux/node_modules` is a link or a real directory, checks it against `ux/package-lock.json` and runs `npm ci` when it differs. `--setup --backend-only` skips `node_modules`. The main checkout keeps its own venv, built as in the README, for plain `./dev.sh`. The command refuses to run in the main checkout and only reads the workspace databases.

## Dependency Rule

All imports point inward. `domain/` has **zero imports** from `adapters/`, `database/`, FastAPI, SQLAlchemy, or any other infrastructure. Verify with `scripts/check_domain_imports.py`.

## Code Style

- All markdown reports and summaries other than README.md should be placed in `documentation/claudes_thoughts/`
- Always place all import statements at the top of the file. One exception (owner decision on #1721): an adapter in `adapters/` may import a heavy third-party package (spaCy, the anthropic SDK, the PDF and HTML readers) that only it needs in the method that first uses it, with a one-line comment, as `adapters/nlp/spacy_processor.py` does. Never in `domain/`. The allowed deferrals are named in `DEFERRED_IMPORTS` in `scripts/check_domain_imports.py`, and any other import below the top of a module fails that check; add a package to the list only for a measured start-up cost.
- Use snake_case for variable and function names
- Use CamelCase for class names
- Use triple double quotes for docstrings

## Best Practices

- **Schema Management**: Use Alembic autogenerate; hand-write only what it can't see (expression indexes, data backfills), as "Schema Management" says. Alembic configuration is at `adapters/persistence/sqlite/alembic.ini` with separate environments for `local.db` and `operations.db`
- **Domain purity**: Domain entities use Python dataclasses, not Pydantic or SQLAlchemy. Pydantic lives in `adapters/web/schemas/` only
- **Code Quality**: Follow PEP 8 style guide for Python code
- **Testing**: Write domain unit tests first (using fake port implementations), then adapter tests, then route tests
- **Environment Variables**: Use `.env` files for sensitive configurations and secrets
- **Virtual Environment**: Always use `local-server/.venv` — activate it before running any Python command
- **Alembic Migrations**: Run migrations from `local-server/` directory with `--config adapters/persistence/sqlite/alembic.ini` or use the helper script `scripts/run_migrations.py`, which migrates the databases the loaded config names (`CONFIG_PATH`, else `local-server/config.json`) from any working directory

## Extraction experiments

The current state of the extraction pipelines is `documentation/extraction/README.md`. Every experiment on them (paid runs, measured pipeline changes, refinement-loop campaigns) gets a page by the rules in `documentation/extraction/experiments/README.md`, not a `claudes_thoughts` report.

## Common Pitfalls

- When comparing UUID values, always cast them to strings, as SQLite stores UUIDs as text
- An endpoint answers 422 for a query parameter it does not declare (`adapters/web/query_params.py`, an app-level dependency). Declare every parameter a route reads, and name the handler argument as it is queried (no `alias` that differs from the Python name)
- Do not import from `legacy/legacy-server/` — use it as a reading reference only
- Do not add backwards compatibility shims for the legacy API or database schema
- Do not switch file-based SQLite engines back to `StaticPool`. File DBs use SQLAlchemy's default `QueuePool` (one connection per thread/session) with `PRAGMA journal_mode=WAL` and a `busy_timeout` set per-connection, because the app runs synchronous DB code on a thread pool and SQLite connections cannot be shared for concurrent statement execution. Only in-memory DBs (`:memory:`) use `StaticPool` (required so every connection sees the same database; WAL is invalid there). See `adapters/persistence/sqlite/connection.py`.

## Testing

- Use `pytest` for running tests
- To avoid having to set `PYTHONPATH` for each test run, update the system path in test files:

```python
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
```
