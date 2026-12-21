#!/usr/bin/env bash
# Start the Context Studio back end (port 8000) and front end (port 3100).
#
# Usage: ./dev.sh [--migrate]
#   --migrate   upgrade local.db and operations.db to head before starting
#
# Needs curl and lsof (plain ./dev.sh); a worktree instance needs git, curl, uv
# (for its venv) and npm (when node_modules is missing or stale), and sqlite3
# for --from-workspace. A missing tool stops it with a line naming the tool and
# how to install it.
#
# The back end runs from local-server/ so it reads local-server/config.json
# and local-server/.env. Ctrl-C stops both servers.
#
# QA instance from a git worktree, beside the main checkout's servers:
#   ./dev.sh --worktree [--from-workspace] [--port-offset N]
#       Set the worktree up (as --setup does), create migrated databases in
#       .qa-instance/ (with --from-workspace: snapshots of the main checkout's
#       workspace; with none there, it stops and says so), write
#       .qa-instance/config.json (from the main checkout's config.json with
#       --from-workspace, else this worktree's), start both servers in the background on
#       8000+N and 3100+N (default N: the first free of 10, 20, ...) and print
#       the URLs. The main checkout's databases are only ever read. A start that
#       fails removes .qa-instance/ again.
#   ./dev.sh --worktree --setup [--backend-only]
#                                           give the worktree what it runs on:
#                                           its own local-server/.venv (uv and its managed
#                                           Python, the version in local-server/.python-version,
#                                           then requirements.txt and requirements-dev.txt under
#                                           constraints.txt), a link to the main checkout's
#                                           local-server/.env, the main checkout's Anthropic key in
#                                           this worktree's gitignored local-server/config.json (so
#                                           paid scripts run; never printed, a key already set here
#                                           is kept), and ux/node_modules (linked per
#                                           package from the main checkout when it holds this
#                                           package-lock.json, else npm ci). Enough for tests and
#                                           the E2E harness. Says what each one is and checks it:
#                                           a venv on another Python stops it, a kept venv gets
#                                           the requirements installed again (a no-op when they
#                                           match), a node_modules
#                                           that is not what package-lock.json pins is
#                                           reinstalled, and a venv that is still the link an
#                                           older version made to the main checkout's is
#                                           replaced by its own. Checks free disk before each
#                                           install; --backend-only skips node_modules and npm ci
#   ./dev.sh --worktree --restart-backend   re-migrate the copies, restart the back end
#   ./dev.sh --worktree --stop              stop both servers, remove the database copies,
#                                           config and logs; keep the venv, .env and
#                                           node_modules, so tests still run without --setup
#   ./dev.sh --worktree --teardown          --stop, then remove what --setup made (the venv,
#                                           the .env link, a config.json it created and
#                                           node_modules): for a worktree
#                                           that is done with
#
# The main checkout keeps its own venv for plain ./dev.sh (README: Install and start).

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SERVER_DIR="$ROOT/local-server"
UX_DIR="$ROOT/ux"
BACKEND_PORT=8000
FRONTEND_PORT=3100
HEALTH_URL="http://127.0.0.1:$BACKEND_PORT/api/v1/admin/health"

fail() { echo "error: $*" >&2; exit 1; }

# Stop with one line naming every missing external tool and how to install it.
require_tools() {
  local tool missing=() hints=()
  for tool in "$@"; do
    command -v "$tool" >/dev/null 2>&1 && continue
    missing+=("$tool")
    case "$tool" in
      sqlite3) hints+=("sqlite3: apt install sqlite3 | brew install sqlite") ;;
      lsof) hints+=("lsof: apt install lsof | brew install lsof") ;;
      curl) hints+=("curl: apt install curl | brew install curl") ;;
      git) hints+=("git: apt install git | brew install git") ;;
      npm) hints+=("npm: install Node.js from https://nodejs.org or brew install node") ;;
      uv) hints+=("uv: https://docs.astral.sh/uv/ | brew install uv") ;;
      *) hints+=("$tool") ;;
    esac
  done
  if [[ ${#missing[@]} -gt 0 ]]; then
    local list="${missing[0]}" hint_list="${hints[0]}" i
    for ((i = 1; i < ${#missing[@]}; i++)); do list+=", ${missing[i]}"; hint_list+="; ${hints[i]}"; done
    fail "missing ${list}; install: ${hint_list}"
  fi
}

usage() { awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0"; }

migrate=false
worktree=false
from_workspace=false
backend_only=false
port_offset=""
action=start
while [[ $# -gt 0 ]]; do
  case "$1" in
    --migrate) migrate=true ;;
    --worktree) worktree=true ;;
    --from-workspace) from_workspace=true ;;
    --port-offset) [[ $# -ge 2 ]] || fail "--port-offset needs a number"; port_offset="$2"; shift ;;
    --port-offset=*) port_offset="${1#*=}" ;;
    --setup) action=setup; worktree=true ;;
    --backend-only) backend_only=true ;;
    --restart-backend) action=restart-backend; worktree=true ;;
    --stop) action=stop; worktree=true ;;
    --teardown) action=teardown; worktree=true ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 1 ;;
  esac
  shift
done

if $backend_only && [[ "$action" != setup ]]; then
  fail "--backend-only goes with --setup"
fi
if ! $worktree && { $from_workspace || [[ -n "$port_offset" ]]; }; then
  fail "--from-workspace and --port-offset need --worktree"
fi

# ---------------------------------------------------------------------------
# QA instance from a git worktree
# ---------------------------------------------------------------------------

STATE_DIR="$ROOT/.qa-instance"
STATE_FILE="$STATE_DIR/state"
LINKS_FILE="$STATE_DIR/links"
STARTING=false  # true while worktree_start runs, so a failure cleans up

# Set MAIN to the main checkout, refusing to run in the main checkout itself.
require_worktree() {
  local git_dir common_dir
  git_dir="$(git -C "$ROOT" rev-parse --path-format=absolute --git-dir 2>/dev/null)" \
    || fail "$ROOT is not a git checkout"
  common_dir="$(git -C "$ROOT" rev-parse --path-format=absolute --git-common-dir)"
  MAIN="$(cd "$common_dir/.." && pwd -P)"
  if [[ "$git_dir" == "$common_dir" || "$ROOT" == "$MAIN" ]]; then
    fail "this is the main checkout. --worktree runs only from a git worktree, so it can never touch the workspace databases or servers here."
  fi
  [[ -d "$MAIN/local-server" ]] || fail "main checkout not found at $MAIN"
}

port_in_use() {
  lsof -nP -iTCP:"$1" -sTCP:LISTEN >/dev/null 2>&1 && return 0
  (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null
}

state_get() { [[ -f "$STATE_FILE" ]] || return 0; sed -n "s/^$1=//p" "$STATE_FILE" | tail -1; }
state_set() {
  touch "$STATE_FILE"
  grep -v "^$1=" "$STATE_FILE" >"$STATE_FILE.tmp" || true
  echo "$1=$2" >>"$STATE_FILE.tmp"
  mv "$STATE_FILE.tmp" "$STATE_FILE"
}

# True when the pid is alive and is the server we started (guards against pid reuse).
is_our_server() {
  local pid="$1" pattern="$2"
  [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null && ps -o command= -p "$pid" | grep -q -- "$pattern"
}

is_recorded() { [[ -f "$LINKS_FILE" ]] && grep -qx -- "$1" "$LINKS_FILE"; }
record_link() { mkdir -p "$STATE_DIR"; is_recorded "$1" || echo "$1" >>"$LINKS_FILE"; }

# Link one path (relative to the repo root) to the main checkout's copy.
link_from_main() {
  local rel="$1" dst="$ROOT/$1" src="$MAIN/$1"
  if [[ -e "$dst" || -L "$dst" ]]; then
    echo "    $rel: already present, kept$(is_recorded "$rel" && echo " (linked by an earlier run)")"
  elif [[ -e "$src" ]]; then
    ln -s "$src" "$dst"
    record_link "$rel"
    echo "    $rel -> main checkout"
  else
    return 1
  fi
}

# Free disk space the installs need, in GB: the venv is about 1 and node_modules
# under 1; the rest is room for uv's and npm's caches.
MIN_FREE_GB_VENV=2
MIN_FREE_GB_NODE=2

# Stop before an install when the disk holding $1 has less than $2 GB free.
require_free_disk() {
  local dir="$1" need_gb="$2" free_kb
  free_kb="$(df -Pk "$dir" | awk 'NR == 2 { print $4 }')"
  if [[ -z "$free_kb" ]] || (( free_kb < need_gb * 1024 * 1024 )); then
    fail "less than ${need_gb} GB free on the disk holding $dir; free some space, then run --setup again"
  fi
}

# The major.minor Python version pinned in $1/.python-version (e.g. 3.14).
pinned_python() {
  local version
  version="$(tr -d '[:space:]' <"$1/.python-version" 2>/dev/null)" || true
  [[ "$version" =~ ^[0-9]+\.[0-9]+ ]] || fail "no Python version in $1/.python-version"
  echo "${BASH_REMATCH[0]}"
}

# Stop when the venv at $1 does not run the Python pinned in $2/.python-version
# (or does not run at all, e.g. its interpreter was uninstalled).
check_venv_python() {
  local venv="$1" pinned actual
  pinned="$(pinned_python "$2")"
  actual="$("$venv/bin/python" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null)" || actual=""
  [[ "$actual" == "$pinned" ]] && return 0
  [[ -n "$actual" ]] && actual="Python $actual" || actual="no working Python"
  venv="$(cd "$venv" 2>/dev/null && pwd -P)" || venv="$1"  # name the venv, not a link to it
  fail "$venv runs $actual, but local-server/.python-version pins $pinned; remove it (rm -rf $venv) and rebuild it: ./dev.sh --worktree --setup from a worktree, or see the README"
}

# Build this worktree's own venv: uv's managed Python at the pinned version (no
# Python from the system, so a removed Homebrew Python can't break it), then the
# requirements under constraints.txt. A failed install removes the partial venv,
# so the next run starts clean.
build_worktree_venv() {
  local venv="$SERVER_DIR/.venv" version
  version="$(pinned_python "$SERVER_DIR")"
  require_tools uv
  require_free_disk "$ROOT" "$MIN_FREE_GB_VENV"
  echo "    local-server/.venv: building its own, Python $version from uv's managed Pythons"
  uv venv -q --seed --managed-python --python "$version" "$venv" \
    || { rm -rf "$venv"; fail "uv could not make a Python $version venv for local-server/.venv; it needs a current uv (uv self update) and, to fetch Python $version, the network, or run: uv python install $version"; }
  record_link local-server/.venv
  install_requirements || { rm -rf "$venv"; fail "installing the requirements failed; removed the partial local-server/.venv"; }
}

# Install requirements.txt and requirements-dev.txt under constraints.txt into
# the worktree's venv. uv leaves what already matches alone, so on a venv that is
# up to date this does nothing, and one left behind by a rebase onto new
# requirements gets what it lacks.
install_requirements() {
  uv pip install -q --python "$SERVER_DIR/.venv/bin/python" -c "$SERVER_DIR/constraints.txt" \
    -r "$SERVER_DIR/requirements.txt" -r "$SERVER_DIR/requirements-dev.txt"
}

# Say what local-server/.venv is, and make it this worktree's own.
setup_venv() {
  local venv="$SERVER_DIR/.venv"
  if [[ -L "$venv" ]]; then
    # What earlier versions of --setup made: a link to the main checkout's venv,
    # shared by every worktree. Remove the link only; the main venv is not touched.
    echo "    local-server/.venv: a link to $(readlink "$venv") (made by an earlier --setup), replacing it with its own venv"
    rm "$venv"
    build_worktree_venv
  elif [[ -d "$venv" ]]; then
    check_venv_python "$venv" "$SERVER_DIR"
    echo "    local-server/.venv: its own venv, kept$(is_recorded local-server/.venv && echo " (built by an earlier run)")"
    if command -v uv >/dev/null 2>&1; then
      install_requirements || fail "installing the requirements into local-server/.venv failed; the venv is kept as it was"
    else
      echo "    local-server/.venv: uv is not installed, so its packages were not checked against requirements.txt"
    fi
    return 0
  else
    build_worktree_venv
  fi
  check_venv_python "$venv" "$SERVER_DIR"
}

# True when the node_modules folder $1 holds what $UX_DIR/package-lock.json pins:
# npm writes node_modules/.package-lock.json last, listing every package it
# installed, and each must be at the version the lockfile pins, with no pinned
# package (other than an optional one) left out. Prints the first differences.
node_modules_matches_lockfile() {
  "$SERVER_DIR/.venv/bin/python" - "$UX_DIR/package-lock.json" "$1/.package-lock.json" <<'PY'
import json, os, sys
lock_path, installed_path = sys.argv[1:]
if not os.path.exists(installed_path):
    print("no .package-lock.json: the install did not finish")
    sys.exit(1)
with open(lock_path) as f:
    pinned = json.load(f).get("packages", {})
with open(installed_path) as f:
    installed = json.load(f).get("packages", {})
problems = []
for path, entry in sorted(pinned.items()):
    if not path or entry.get("link") or entry.get("optional"):
        continue
    have = installed.get(path)
    if have is None:
        problems.append(f"{path} is not installed")
    elif have.get("version") != entry.get("version"):
        problems.append(f"{path} is {have.get('version')}, package-lock.json pins {entry.get('version')}")
for path, have in sorted(installed.items()):
    if path not in pinned:
        problems.append(f"{path} is installed but package-lock.json does not pin it")
for line in problems[:3]:
    print(line)
if len(problems) > 3:
    print(f"and {len(problems) - 3} more")
sys.exit(1 if problems else 0)
PY
}

# True when the main checkout's node_modules is a finished install of this
# worktree's package-lock.json: npm writes .package-lock.json last, and a
# half-finished install leaves empty package folders (or empty scope folders)
# behind.
main_node_modules_usable() {
  local main_nm="$1" empty
  cmp -s "$UX_DIR/package-lock.json" "$MAIN/ux/package-lock.json" || return 1
  [[ -f "$main_nm/.package-lock.json" ]] || return 1
  empty="$(find "$main_nm" -mindepth 1 -maxdepth 2 -type d -empty -not -name ".*" 2>/dev/null | head -1)"
  [[ -z "$empty" ]] || return 1
  node_modules_matches_lockfile "$main_nm" >/dev/null
}

# Say what ux/node_modules is (a link or a real directory), check it against
# package-lock.json, and reinstall it with npm ci when it does not match.
setup_node_modules() {
  local nm="$UX_DIR/node_modules" main_nm="$MAIN/ux/node_modules" entry kind="" problems
  if [[ -L "$nm" ]]; then
    kind="a link to $(readlink "$nm")"
  elif [[ -d "$nm" ]]; then
    if is_recorded ux/node_modules && [[ -n "$(find "$nm" -mindepth 1 -maxdepth 1 -type l | head -1)" ]]; then
      kind="a folder of per-package links to the main checkout (made by an earlier run)"
    else
      kind="a real directory"
    fi
  elif [[ -e "$nm" ]]; then
    kind="not a directory"
  fi

  if [[ -n "$kind" ]]; then
    if problems="$(node_modules_matches_lockfile "$nm")"; then
      echo "    ux/node_modules: $kind, matches package-lock.json, kept"
      return 0
    fi
    echo "    ux/node_modules: $kind, does not match package-lock.json:"
    sed 's/^/      /' <<<"$problems"
    # Remove the link or the folder of links itself, never what a link points to.
    if [[ -L "$nm" || -f "$nm" ]]; then rm "$nm"; else rm -rf "$nm"; fi
  fi

  if [[ -d "$main_nm" ]] && main_node_modules_usable "$main_nm"; then
    mkdir "$nm"
    record_link ux/node_modules
    for entry in "$main_nm"/* "$main_nm/.bin" "$main_nm/.package-lock.json"; do
      if [[ -e "$entry" ]]; then ln -s "$entry" "$nm/$(basename "$entry")"; fi
    done
    echo "    ux/node_modules: linked per package to the main checkout's, which matches package-lock.json"
  else
    echo "    ux/node_modules: running npm ci here (the main checkout has no complete install of this package-lock.json)"
    require_tools npm
    require_free_disk "$UX_DIR" "$MIN_FREE_GB_NODE"
    record_link ux/node_modules
    (cd "$UX_DIR" && npm ci --no-audit --no-fund --loglevel=error)
  fi
}

# Give this worktree's gitignored local-server/config.json the Anthropic key the
# main checkout's config.json holds, so the paid benchmark scripts run here. The
# file is created with just that key when absent (the app fills in the rest),
# and only a blank key is filled when it exists. A key already set here is kept.
# The key is never printed, and nothing is written unless git ignores the file.
carry_llm_key() {
  local rel=local-server/config.json status
  if ! git -C "$ROOT" check-ignore -q "$rel"; then
    echo "    $rel: git does not ignore it here, so no key is copied into it (add it to .gitignore)"
    return 0
  fi
  status="$("$SERVER_DIR/.venv/bin/python" - "$MAIN/local-server/config.json" "$SERVER_DIR/config.json" <<'PY'
import json, os, sys

def read_key(path):
    """The file's llm.anthropic_api_key when it is a non-blank string, else ''."""
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        return ""
    try:
        with open(path) as f:
            llm = json.load(f).get("llm")
    except (OSError, ValueError, AttributeError):
        return ""
    key = llm.get("anthropic_api_key") if isinstance(llm, dict) else None
    return key if isinstance(key, str) else ""

main_path, here_path = sys.argv[1:]
if read_key(here_path):
    print("kept")
    sys.exit()
key = read_key(main_path)
if not key:
    print("main-has-no-key" if os.path.isfile(main_path) else "main-has-no-config")
    sys.exit()
config, existed = {}, os.path.isfile(here_path) and os.path.getsize(here_path) > 0
if existed:
    try:
        with open(here_path) as f:
            config = json.load(f)
    except (OSError, ValueError):
        print("unreadable")
        sys.exit()
    if not isinstance(config, dict) or not isinstance(config.get("llm", {}), dict):
        print("unreadable")
        sys.exit()
config.setdefault("llm", {})["anthropic_api_key"] = key
fd = os.open(here_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as f:
    json.dump(config, f, indent=2)
print("filled" if existed else "created")
PY
)" || fail "could not read or write $rel while carrying the Anthropic key over"
  case "$status" in
    kept) echo "    $rel: already has an Anthropic key, kept" ;;
    created)
      record_link "$rel"
      echo "    $rel: created with the main checkout's Anthropic key (git ignores it)" ;;
    filled) echo "    $rel: blank Anthropic key filled from the main checkout's (git ignores the file)" ;;
    unreadable) echo "    $rel: not valid JSON here, so the Anthropic key was not copied; fix or remove it and run --setup again" ;;
    main-has-no-config)
      echo "    $rel: the main checkout has no config.json, so there is no Anthropic key to copy."
      echo "      Paid scripts (--spend) stop until llm.anthropic_api_key is set here, or CONFIG_PATH names another config" ;;
    *)
      echo "    $rel: the main checkout's config.json has no Anthropic key, so none was copied."
      echo "      Paid scripts (--spend) stop until llm.anthropic_api_key is set here, or CONFIG_PATH names another config" ;;
  esac
}

setup_worktree() {
  echo "==> Setting up this worktree (main checkout: $MAIN)"
  mkdir -p "$STATE_DIR"

  setup_venv

  link_from_main local-server/.env || echo "    local-server/.env: none in the main checkout, skipped"

  carry_llm_key

  if $backend_only; then
    echo "    ux/node_modules: skipped (--backend-only)"
  else
    setup_node_modules
  fi
}

remove_links() {
  [[ -f "$LINKS_FILE" ]] || return 0
  local rel dst
  while IFS= read -r rel; do
    [[ -n "$rel" ]] || continue
    dst="$ROOT/$rel"
    case "$rel" in
      local-server/.venv|local-server/.env|local-server/config.json|ux/node_modules) ;;
      *) echo "    skipped unexpected entry: $rel"; continue ;;
    esac
    if [[ -L "$dst" ]]; then
      rm "$dst"
    elif [[ -d "$dst" ]]; then
      rm -rf "$dst"  # a venv we built, our per-package link folder or an npm ci install
    elif [[ -f "$dst" ]]; then
      rm "$dst"  # the config.json setup made to carry the Anthropic key
    fi
    echo "    removed $rel"
  done <"$LINKS_FILE"
}

# Read the main checkout's database paths (config.json, else the defaults),
# resolved against its local-server/. Prints "local_db<TAB>operations_db".
main_db_paths() {
  "$SERVER_DIR/.venv/bin/python" - "$MAIN/local-server" <<'PY'
import json, os, sys
server_dir = sys.argv[1]
db = {}
path = os.path.join(server_dir, "config.json")
if os.path.exists(path) and os.path.getsize(path) > 0:
    with open(path) as f:
        db = json.load(f).get("database") or {}
def resolve(value, default):
    return os.path.realpath(os.path.join(server_dir, os.path.expanduser(value or default)))
print(resolve(db.get("local_db_path"), "./local.db") + "\t" + resolve(db.get("operations_db_path"), "./operations.db"))
PY
}

snapshot_workspace() {
  local paths src_local src_ops
  paths="$(main_db_paths)"
  src_local="${paths%%$'\t'*}"
  src_ops="${paths#*$'\t'}"
  [[ -f "$src_local" ]] || fail "--from-workspace has nothing to copy: the main checkout has no local.db (looked for $src_local). Run ./dev.sh --worktree for fresh databases."
  echo "==> Snapshotting the workspace databases into .qa-instance/ (read only)"
  sqlite3 -readonly "$src_local" ".backup '$STATE_DIR/local.db'"
  if [[ -f "$src_ops" ]]; then
    sqlite3 -readonly "$src_ops" ".backup '$STATE_DIR/operations.db'"
  fi
  # Saved source originals live beside local.db.
  if [[ -d "$(dirname "$src_local")/sources" ]]; then
    cp -R "$(dirname "$src_local")/sources" "$STATE_DIR/sources"
  fi
}

# Upgrade the copies to head. The URLs are explicit, so the copies are migrated
# whatever config the script would load. Refuses any path outside .qa-instance/.
migrate_copies() {
  local db
  for db in "$STATE_DIR/local.db" "$STATE_DIR/operations.db"; do
    [[ "$(cd "$(dirname "$db")" && pwd -P)" == "$STATE_DIR" && "$STATE_DIR" == "$ROOT/.qa-instance" ]] \
      || fail "refusing to migrate $db: not in this worktree's .qa-instance/"
  done
  echo "==> Migrating the copies to head"
  (cd "$SERVER_DIR" && .venv/bin/python scripts/run_migrations.py all upgrade head \
    --local-db-url "sqlite:///$STATE_DIR/local.db" \
    --operations-db-url "sqlite:///$STATE_DIR/operations.db") >"$STATE_DIR/migrate.log" 2>&1 \
    || { tail -20 "$STATE_DIR/migrate.log" >&2; fail "migration failed$($STARTING && echo "; removing .qa-instance/" || echo " (log: .qa-instance/migrate.log)")"; }
}

# Write .qa-instance/config.json from this worktree's config.json (unless setup
# made it with only the carried key), else the
# main checkout's, else config.example.json, pointing everything the instance
# writes into .qa-instance/. With --from-workspace the main checkout's comes
# first: the instance runs on the workspace's data, so it takes the workspace's
# configuration too (decision models, LLM settings), not a stale worktree copy.
write_config() {
  local base candidates
  if $from_workspace; then
    candidates=("$MAIN/local-server/config.json" "$SERVER_DIR/config.json" "$SERVER_DIR/config.example.json")
  elif is_recorded local-server/config.json; then
    # setup made this worktree's config.json with only the key (carry_llm_key),
    # which is not a configuration to run on: the main checkout's is.
    candidates=("$MAIN/local-server/config.json" "$SERVER_DIR/config.json" "$SERVER_DIR/config.example.json")
  else
    candidates=("$SERVER_DIR/config.json" "$MAIN/local-server/config.json" "$SERVER_DIR/config.example.json")
  fi
  for base in "${candidates[@]}"; do
    [[ -s "$base" ]] && break
  done
  echo "==> Writing .qa-instance/config.json (from $base)"
  local other
  for other in "$SERVER_DIR/config.json" "$MAIN/local-server/config.json"; do
    if [[ "$other" != "$base" && -s "$other" ]] && ! cmp -s "$base" "$other" && ! { is_recorded local-server/config.json && [[ "$other" == "$SERVER_DIR/config.json" ]]; }; then
      echo "    note: $other differs and was not used"
    fi
  done
  "$SERVER_DIR/.venv/bin/python" - "$base" "$STATE_DIR" "$1" "$2" <<'PY'
import json, os, sys
base, state_dir, backend_port, frontend_port = sys.argv[1:]
with open(base) as f:
    config = json.load(f)
server = config.setdefault("server", {})
server["port"] = int(backend_port)
server["ui_base_url"] = f"http://localhost:{frontend_port}"
server.pop("cors_origins", None)  # follow ui_base_url only
database = config.setdefault("database", {})
database["local_db_path"] = os.path.join(state_dir, "local.db")
database["operations_db_path"] = os.path.join(state_dir, "operations.db")
reference = config.setdefault("reference", {})
reference["reference_db_path"] = os.path.join(state_dir, "reference.db")
reference.setdefault("proxy", {})["cache_db_path"] = os.path.join(state_dir, "reference_api_cache.db")
config.pop("sync", None)  # never sync a QA copy to the workspace's remote
path = os.path.join(state_dir, "config.json")
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as f:
    json.dump(config, f, indent=2)
PY
}

# Wait for a URL to answer 200 while the process stays up.
wait_healthy() {
  local url="$1" pid="$2" timeout="$3" i
  for ((i = 0; i < timeout; i++)); do
    if curl -fs --max-time 2 "$url" >/dev/null 2>&1; then
      return 0
    fi
    kill -0 "$pid" 2>/dev/null || return 1
    sleep 1
  done
  return 1
}

# What a failed server start says about .qa-instance/: a failed first start
# removes it (see abort_start); a failed restart keeps the databases.
files_note() {
  if $STARTING; then
    echo "; removing .qa-instance/"
  else
    echo ". Files are kept; run ./dev.sh --worktree --stop to clean up."
  fi
}

start_backend() {
  local port pid
  port="$(state_get BACKEND_PORT)"
  (cd "$SERVER_DIR" && CONFIG_PATH="$STATE_DIR/config.json" PYTHONUNBUFFERED=1 \
    exec nohup .venv/bin/python app.py >>"$STATE_DIR/backend.log" 2>&1 </dev/null) &
  pid=$!
  state_set BACKEND_PID "$pid"
  echo "==> Starting back end on :$port (log: .qa-instance/backend.log)"
  if ! wait_healthy "http://127.0.0.1:$port/api/v1/admin/health" "$pid" 180; then
    tail -20 "$STATE_DIR/backend.log" >&2
    stop_server BACKEND_PID app.py
    fail "back end did not become healthy$(files_note)"
  fi
}

start_frontend() {
  local port backend_port pid
  port="$(state_get FRONTEND_PORT)"
  backend_port="$(state_get BACKEND_PORT)"
  # VITE_API_BASE_URL sets both the API client's base URL and the /api proxy target.
  (cd "$UX_DIR" && VITE_API_BASE_URL="http://localhost:$backend_port" \
    exec nohup ./node_modules/.bin/vite --port="$port" --strictPort >"$STATE_DIR/frontend.log" 2>&1 </dev/null) &
  pid=$!
  state_set FRONTEND_PID "$pid"
  echo "==> Starting front end on :$port (log: .qa-instance/frontend.log)"
  if ! wait_healthy "http://localhost:$port/" "$pid" 60; then
    tail -20 "$STATE_DIR/frontend.log" >&2
    stop_server FRONTEND_PID vite
    stop_server BACKEND_PID app.py
    fail "front end did not start$(files_note)"
  fi
}

stop_server() {
  local key="$1" pattern="$2" pid i
  pid="$(state_get "$key")"
  if is_our_server "$pid" "$pattern"; then
    kill "$pid" 2>/dev/null || true
    for ((i = 0; i < 20; i++)); do
      kill -0 "$pid" 2>/dev/null || break
      sleep 0.5
    done
    kill -9 "$pid" 2>/dev/null || true
    echo "    stopped $pattern (pid $pid)"
  fi
  if [[ -f "$STATE_FILE" ]]; then state_set "$key" ""; fi
}

choose_ports() {
  local offset
  if [[ -n "$port_offset" ]]; then
    [[ "$port_offset" =~ ^[0-9]+$ ]] && ((port_offset >= 1 && port_offset <= 999)) \
      || fail "--port-offset must be a number from 1 to 999"
    offset="$port_offset"
  else
    for offset in $(seq 10 10 190) ""; do
      [[ -n "$offset" ]] || fail "no free port pair found for offsets 10..190; pass --port-offset"
      port_in_use $((BACKEND_PORT + offset)) || port_in_use $((FRONTEND_PORT + offset)) || break
    done
  fi
  QA_BACKEND_PORT=$((BACKEND_PORT + offset))
  QA_FRONTEND_PORT=$((FRONTEND_PORT + offset))
  local port
  for port in "$QA_BACKEND_PORT" "$QA_FRONTEND_PORT"; do
    port_in_use "$port" && fail "port $port is already in use (lsof -nP -iTCP:$port -sTCP:LISTEN)"
  done
  return 0
}

print_urls() {
  echo "==> QA instance ready"
  echo "    UI   http://localhost:$(state_get FRONTEND_PORT)"
  echo "    API  http://localhost:$(state_get BACKEND_PORT)"
  echo "    Data .qa-instance/ ($(state_get SOURCE))"
  echo "    Restart the back end: ./dev.sh --worktree --restart-backend"
  echo "    Stop (keeps the venv and node_modules): ./dev.sh --worktree --stop"
}

# The EXIT trap of worktree_start: after a failed start, stop what it started and
# remove the instance's files, keeping the setup. A finished start does nothing.
abort_start() {
  local status=$?
  trap - EXIT INT TERM
  if $STARTING && [[ $status -ne 0 ]]; then
    STARTING=false
    worktree_stop quiet || true
    rmdir "$STATE_DIR" 2>/dev/null || true
  fi
  exit "$status"
}

worktree_start() {
  if [[ -f "$STATE_FILE" ]]; then
    if is_our_server "$(state_get BACKEND_PID)" app.py || is_our_server "$(state_get FRONTEND_PID)" vite; then
      fail "a QA instance is already running here (UI :$(state_get FRONTEND_PORT)). Use --restart-backend or --stop."
    fi
    fail ".qa-instance/ is left from an earlier instance. Run ./dev.sh --worktree --stop first."
  fi
  # From here a start that fails removes .qa-instance/ (not the venv and links
  # setup made), so the next run does not refuse on what this one left.
  STARTING=true
  trap abort_start EXIT
  trap 'exit 1' INT TERM
  choose_ports
  [[ "$QA_BACKEND_PORT" != 8000 && "$QA_FRONTEND_PORT" != 3100 ]] || fail "refusing the main ports 8000/3100"
  setup_worktree
  [[ -x "$UX_DIR/node_modules/.bin/vite" ]] || fail "ux/node_modules has no vite"

  state_set BACKEND_PORT "$QA_BACKEND_PORT"
  state_set FRONTEND_PORT "$QA_FRONTEND_PORT"
  if $from_workspace; then
    snapshot_workspace
    state_set SOURCE "snapshot of the workspace"
  else
    state_set SOURCE "fresh databases"
  fi
  migrate_copies
  write_config "$QA_BACKEND_PORT" "$QA_FRONTEND_PORT"
  start_backend
  start_frontend
  STARTING=false
  print_urls
}

worktree_restart_backend() {
  [[ -f "$STATE_FILE" ]] || fail "no QA instance in this worktree; start one with ./dev.sh --worktree"
  local port
  port="$(state_get BACKEND_PORT)"
  echo "==> Restarting the back end on :$port"
  stop_server BACKEND_PID app.py
  port_in_use "$port" && fail "port $port is still in use by another process"
  migrate_copies
  start_backend
  print_urls
}

# Stop the servers and remove the instance's data (everything in .qa-instance/
# except the record of what setup made). The venv, .env and node_modules stay:
# tests need them. With "quiet", it does not mention them (--teardown removes
# them next).
worktree_stop() {
  local quiet="${1:-}"
  if [[ ! -d "$STATE_DIR" ]]; then
    echo "No QA instance or setup in this worktree."
    return 0
  fi
  echo "==> Stopping the QA instance"
  stop_server FRONTEND_PID vite
  stop_server BACKEND_PID app.py
  find "$STATE_DIR" -mindepth 1 -maxdepth 1 ! -name links -exec rm -rf {} +
  echo "    removed .qa-instance/ data (database copies, config, logs)"
  if [[ "$quiet" == quiet ]]; then
    return 0
  elif [[ -f "$LINKS_FILE" ]]; then
    echo "    kept the venv, .env and node_modules; ./dev.sh --worktree --teardown removes them"
  else
    rmdir "$STATE_DIR"
  fi
}

# --stop, then remove what --setup made (venv, .env link, node_modules) and the rest of .qa-instance/.
worktree_teardown() {
  worktree_stop quiet
  [[ -d "$STATE_DIR" ]] || return 0
  echo "==> Removing what --setup made"
  remove_links
  rm -rf "$STATE_DIR"
}

if $worktree; then
  $migrate && fail "--migrate is for the main servers; --worktree always migrates its copies"
  if [[ "$action" != start ]] && { $from_workspace || [[ -n "$port_offset" ]]; }; then
    fail "--from-workspace and --port-offset apply only when starting an instance"
  fi
  require_tools git
  require_worktree
  case "$action" in
    start|setup|restart-backend) require_tools curl ;;
  esac
  case "$action" in
    start|setup)
      # uv builds the venv (and runs the lockfile check); npm is checked where
      # node_modules turns out to need installing.
      [[ -d "$SERVER_DIR/.venv" && ! -L "$SERVER_DIR/.venv" ]] || require_tools uv
      ;;
  esac
  if [[ "$action" == start ]] && $from_workspace; then require_tools sqlite3; fi
  case "$action" in
    start) worktree_start ;;
    setup) setup_worktree; echo "==> Set up. Run ./dev.sh --worktree --teardown to remove what it made." ;;
    restart-backend) worktree_restart_backend ;;
    stop) worktree_stop ;;
    teardown) worktree_teardown ;;
  esac
  exit 0
fi

# ---------------------------------------------------------------------------
# Main servers (8000/3100)
# ---------------------------------------------------------------------------

require_tools curl lsof
[[ -e "$SERVER_DIR/.venv" ]] || fail "missing local-server/.venv — see the README's Quick start (it needs Python $(pinned_python "$SERVER_DIR"), from local-server/.python-version)"
check_venv_python "$SERVER_DIR/.venv" "$SERVER_DIR"
[[ -f "$SERVER_DIR/config.json" ]] || fail "missing local-server/config.json"
[[ -x "$UX_DIR/node_modules/.bin/vite" ]] || fail "missing ux/node_modules — run: cd ux && npm install"

for port in "$BACKEND_PORT" "$FRONTEND_PORT"; do
  if lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then
    fail "port $port is already in use (lsof -nP -iTCP:$port -sTCP:LISTEN)"
  fi
done

if $migrate; then
  echo "==> Running migrations"
  (cd "$SERVER_DIR" && .venv/bin/python scripts/run_migrations.py all upgrade head)
fi

pids=()
cleanup() {
  trap - INT TERM EXIT
  echo
  echo "==> Stopping servers"
  for pid in "${pids[@]}"; do
    kill "$pid" 2>/dev/null || true
  done
  wait 2>/dev/null || true
}
trap cleanup INT TERM EXIT

echo "==> Starting back end on :$BACKEND_PORT (logs also in local-server/logs/context_studio.log)"
(cd "$SERVER_DIR" && exec .venv/bin/python app.py) &
pids+=($!)

echo "==> Starting front end on :$FRONTEND_PORT"
(cd "$UX_DIR" && exec ./node_modules/.bin/vite --port="$FRONTEND_PORT") &
pids+=($!)

# Report when the back end is ready; startup loads models and can take a while.
for _ in $(seq 1 180); do
  if curl -fs "$HEALTH_URL" >/dev/null 2>&1; then
    echo "==> Ready: http://localhost:$FRONTEND_PORT (API http://localhost:$BACKEND_PORT)"
    break
  fi
  kill -0 "${pids[0]}" 2>/dev/null \
    || fail "back end exited during startup (a database behind the code? ./dev.sh --migrate upgrades both)"
  sleep 1
done

# Exit (and stop the other server) as soon as either one stops.
while kill -0 "${pids[0]}" 2>/dev/null && kill -0 "${pids[1]}" 2>/dev/null; do
  sleep 1
done
echo "==> A server stopped; shutting down the other"
