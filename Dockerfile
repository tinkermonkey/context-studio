# The Context Studio server as a container image: the desktop entry point, the same-origin UI, the
# embedding model and the pinned runtime packages, so a container starts offline.
#
#   docker build -t context-studio-server .
#   docker run -d --name context-studio --network host \
#     -v /srv/context-studio/data:/data -v /srv/context-studio/logs:/logs context-studio-server
#
# The server binds 127.0.0.1 and ::1 only (the REST API has no login), so a published port
# (-p 8765:8765) cannot reach it: run it with host networking and reach it from the same host
# through a proxy or tunnel that sends `Host: 127.0.0.1:8765`. README: "Running the server behind
# a proxy or tunnel". scripts/check_server_image.py runs the checks a release should repeat.
#
# /data holds config.json (written on first run, with the MCP token), local.db and operations.db;
# /logs holds the log file. They are the only volumes. The container runs as user 10001: a folder
# mounted from the host must be writable by it (or start the container with --user).
# Leave --exit-on-stdin-eof out of the command: a detached container's stdin is closed.

# ---------------------------------------------------------------------------------------------
# The UI, built for the same origin as the API (npm run build:desktop: API calls go to the page's
# own address, whatever name a proxy gives it).
FROM node:24-slim AS ui
WORKDIR /build/ux
COPY ux/package.json ux/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY ux/ ./
RUN npm run build:desktop

# ---------------------------------------------------------------------------------------------
# The Python environment and the embedding model. Every package is installed at the version in
# local-server/constraints.txt, the one the tests and the desktop payload run.
FROM python:3.14-slim AS runtime-files
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1
RUN python -m venv --without-pip /opt/venv
COPY local-server/constraints.txt local-server/requirements-runtime.txt /build/
RUN pip --python /opt/venv/bin/python install --no-compile \
      -c /build/constraints.txt -r /build/requirements-runtime.txt \
 && find /opt/venv -type d \( -name tests -o -name test \) -prune -exec rm -rf {} + \
 && find /opt/venv -name '*.pyi' -delete \
 && /opt/venv/bin/python -m compileall -q -j 0 --invalidation-mode unchecked-hash /opt/venv/lib > /dev/null

# The embedding model's ONNX export and tokenizer files, as a folder the server loads from disk
# (the files of MODEL_FILES in local-server/adapters/embedding/onnx_embedding.py, the same ones
# app/build_payload.sh bundles).
RUN /opt/venv/bin/python - <<'PYEOF'
from huggingface_hub import snapshot_download

snapshot_download(
    "sentence-transformers/all-MiniLM-L12-v2",
    local_dir="/opt/model",
    allow_patterns=[
        "onnx/model.onnx",
        "tokenizer.json",
        "modules.json",
        "sentence_bert_config.json",
        "1_Pooling/config.json",
    ],
)
PYEOF

# The server: only what runs (code, migrations, pipeline configs, bundled data files), as in the
# desktop payload.
COPY local-server/adapters /opt/server/adapters
COPY local-server/domain /opt/server/domain
COPY local-server/utils /opt/server/utils
COPY local-server/configs /opt/server/configs
COPY local-server/datafiles /opt/server/datafiles
COPY local-server/app.py local-server/config.py local-server/desktop_entry.py /opt/server/

# Compile the server's bytecode now: it runs with -B and the application folder is not writable.
# (The packages' tests and stubs were dropped, and their bytecode compiled, after they installed.)
RUN rm -rf /opt/model/.cache \
 && /opt/venv/bin/python -m compileall -q -j 0 --invalidation-mode unchecked-hash /opt/server > /dev/null

# ---------------------------------------------------------------------------------------------
FROM python:3.14-slim
LABEL org.opencontainers.image.title="Context Studio server" \
      org.opencontainers.image.source="https://github.com/tinkermonkey/context-studio" \
      org.opencontainers.image.licenses="MIT"

# HOME is a folder any user can write, so a container started with --user still has one
ENV PATH=/opt/venv/bin:$PATH HOME=/tmp PYTHONUNBUFFERED=1
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin contextstudio \
 && mkdir /data /logs \
 && chown contextstudio /data /logs \
 && chmod 700 /data /logs

COPY --from=runtime-files /opt/venv /opt/venv
COPY --from=runtime-files /opt/model /app/model
COPY --from=runtime-files /opt/server /app/server
COPY --from=ui /build/ux/dist /app/ui

USER contextstudio
WORKDIR /data
VOLUME ["/data", "/logs"]

# No EXPOSE: the port is on the container's loopback, which only host networking shares
HEALTHCHECK --interval=30s --timeout=10s --start-period=120s --retries=3 \
  CMD ["python", "-I", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/api/v1/admin/health', timeout=8)"]

ENTRYPOINT ["python", "-I", "-B", "/app/server/desktop_entry.py"]
CMD ["--data-dir", "/data", "--log-dir", "/logs", "--ui-dir", "/app/ui", "--model-dir", "/app/model", "--port", "8765"]
