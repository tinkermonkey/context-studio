#!/usr/bin/env bash
# Build the desktop app's runtime payload: the Python interpreter, the server, the UI
# and the embedding model, in the one folder the shell bundles as a Tauri resource.
#
# Usage: app/build_payload.sh [output-dir]      (default: app/payload, git-ignored)
#
# Layout of the payload (the shell runs it from its resource folder, Resources/payload):
#   python/    relocatable CPython, pinned below (python-build-standalone)
#   server/    local-server's code and migrations, plus desktop_entry.py
#   ui/        the same-origin UI build (npm run build:desktop)
#   model/     the embedding model's ONNX export and tokenizer files, as a folder (no download at run time)
#
# The shell starts the server with
#   payload/python/bin/python3 -I -B payload/server/desktop_entry.py \
#     --data-dir D --log-dir L --ui-dir payload/ui --model-dir payload/model --exit-on-stdin-eof
#
# Needs network (the interpreter, the packages, the model), Apple silicon, node and
# ux/node_modules. Downloads are cached in app/.build-cache.
set -euo pipefail

PBS_RELEASE="20261201"
PBS_PYTHON="3.14.10"
PBS_SHA256="3106ec6408d5b9ebbb759ca09a1206e5191223d571af57de5fb34fe8c30fa703"
PBS_ARCHIVE="cpython-${PBS_PYTHON}+${PBS_RELEASE}-aarch64-apple-darwin-install_only_stripped.tar.gz"
EMBEDDING_MODEL="sentence-transformers/all-MiniLM-L12-v2"

APP="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$APP/.." && pwd)"
OUT="${1:-$APP/payload}"
mkdir -p "$OUT"
PAYLOAD="$(cd "$OUT" && pwd)"
CACHE="$APP/.build-cache"

if [[ "$(uname -s)-$(uname -m)" != "Darwin-arm64" ]]; then
  echo "build_payload.sh builds the Apple-silicon macOS payload only" >&2
  exit 1
fi
[[ -d "$REPO/ux/node_modules" ]] || { echo "run npm ci in ux/ first" >&2; exit 1; }

find "$PAYLOAD" -mindepth 1 -maxdepth 1 ! -name .gitkeep -exec rm -rf {} +
mkdir -p "$CACHE"

# 1. The interpreter, checked against its pinned digest.
if [[ ! -f "$CACHE/$PBS_ARCHIVE" ]]; then
  curl -fsSL -o "$CACHE/$PBS_ARCHIVE" \
    "https://github.com/astral-sh/python-build-standalone/releases/download/${PBS_RELEASE}/${PBS_ARCHIVE//+/%2B}"
fi
echo "$PBS_SHA256  $CACHE/$PBS_ARCHIVE" | shasum -a 256 -c - > /dev/null
tar -xzf "$CACHE/$PBS_ARCHIVE" -C "$PAYLOAD"
PY="$PAYLOAD/python/bin/python3"
"$PY" -VV

# 2. The runtime dependencies (local-server/requirements-runtime.txt), every package at the
#    version in local-server/constraints.txt: the versions the tests run.
"$PY" -m pip install --quiet --no-cache-dir --disable-pip-version-check --no-compile \
  -c "$REPO/local-server/constraints.txt" -r "$REPO/local-server/requirements-runtime.txt"
SITE="$("$PY" -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')"
PYLIB="$(dirname "$SITE")"

# 3. The server: only what runs (code, migrations, pipeline configs, bundled data files),
#    without tests, scripts, validation corpora, logs, databases or local config.
mkdir -p "$PAYLOAD/server"
(cd "$REPO/local-server" && rsync -aR \
  --exclude '__pycache__' --exclude '*.db*' --exclude '/datafiles/validation' \
  adapters domain utils configs datafiles app.py config.py desktop_entry.py \
  "$PAYLOAD/server/")

# 4. The UI, built for the same origin as the API.
(cd "$REPO/ux" && npm run build:desktop --silent -- --outDir "$PAYLOAD/ui" --emptyOutDir > /dev/null)

# 5. The embedding model, as the plain folder the server loads from disk: the ONNX export
#    (onnx/model.onnx) and the tokenizer and pooling files. The patterns are the files of
#    MODEL_FILES in local-server/adapters/embedding/onnx_embedding.py (a unit test keeps them
#    in step); no safetensors, PyTorch or other ONNX/OpenVINO exports.
"$PY" - "$EMBEDDING_MODEL" "$PAYLOAD/model" <<'PYEOF'
import sys
from huggingface_hub import snapshot_download

snapshot_download(
    sys.argv[1],
    local_dir=sys.argv[2],
    allow_patterns=[
        "onnx/model.onnx",
        "tokenizer.json",
        "modules.json",
        "sentence_bert_config.json",
        "1_Pooling/config.json",
    ],
)
PYEOF
rm -rf "$PAYLOAD/model/.cache"

# 6. Drop what the app never runs: headers, tests, stubs, pip, tk/idle and the demos.
find "$PAYLOAD/python" -type d -name include -prune -exec rm -rf {} +
find "$SITE" -type d \( -name tests -o -name test \) -prune -exec rm -rf {} +
find "$SITE" -name '*.pyi' -delete
rm -rf "$SITE"/pip* "$PYLIB"/{tkinter,idlelib,ensurepip,turtledemo} \
  "$PAYLOAD/python/lib"/{tcl*,tk*,itcl*,thread*} "$PAYLOAD/python/share"
find "$PAYLOAD/python/bin" -type l ! -name python3 -delete

# 7. Bytecode, so nothing is written into the bundle at run time (-B). unchecked-hash
#    keeps it valid when bundling changes file times.
"$PY" -m compileall -q -j 0 --invalidation-mode unchecked-hash \
  "$PAYLOAD/python/lib" "$PAYLOAD/server" > /dev/null || true

du -sh "$PAYLOAD"/* "$PAYLOAD"
