# Context Studio desktop shell

A Tauri v2 shell that runs the local server and shows the UI it serves.

1. It stops a server a crashed run left behind (`server.pid` in the data folder).
2. It starts `desktop_entry.py` from the payload, with the app-data and log folders, and keeps the server's stdin open.
3. The server prints `CS_READY {"port": N}`; the shell then polls `/api/v1/admin/health` (120 s).
4. It navigates its window to `http://127.0.0.1:N/`. The server serves the UI there, so the UI and API share an origin.

Until then the window shows `splash/index.html`. If the server does not start, stops later, or never gets healthy, the window shows the same page with the reason, the log folder and a Restart button. Nothing restarts the server by itself.

Quitting closes the server's stdin (the server exits gracefully) and kills it after 10 s. A second launch focuses the running window. If the shell dies (`kill -9`), the server sees its stdin close and exits.

Start-up timings (`setup`, `server-spawned`, `ready-line`, `healthy`, `ui-loaded`, ...) go to `startup-timings.log` in the log folder; the server's stderr to `server-stderr.log`.

## The payload

The shell runs what it finds in `payload/` (copied into the app bundle as `Contents/Resources/payload/`). `app/build_payload.sh` builds `app/payload/` (git-ignored except `.gitkeep`; Apple silicon macOS, needs network and `ux/node_modules`):

```text
payload/python/bin/python3        relocatable CPython (python-build-standalone, pinned and checked by digest) with the packages of local-server/requirements-runtime.txt, each at the version in local-server/constraints.txt
payload/server/desktop_entry.py   the server: local-server's code, migrations, pipeline configs and data files
payload/ui/                       the same-origin UI build (npm run build:desktop in ux/)
payload/model/                    the embedding model (its ONNX export and tokenizer), loaded from disk and never downloaded
```

The shell starts the server with

```bash
payload/python/bin/python3 -I -B payload/server/desktop_entry.py \
  --data-dir D --log-dir L --ui-dir payload/ui --model-dir payload/model --exit-on-stdin-eof
```

### The pinned packages

`local-server/constraints.txt` pins every package, direct and transitive, to one version: the versions CI runs the tests on and the ones the payload ships. `build_payload.sh` and both CI installs pass it to pip with `-c`, so a package that is newer on build day does not get into the app. It is resolved for Python 3.14 across platforms (uv's `--universal`), so the one file serves this macOS arm64 build and the Linux CI runners: packages only one platform needs (the Windows terminal colour package, say) carry an environment marker and are skipped where they do not apply.

To move to newer releases, run `local-server/scripts/refresh_constraints.sh` (`--keep` re-pins only what a requirements file changed), run the unit tests, rebuild the payload and run `app/check_payload.py`, then commit the file. A unit test (`tests/unit/test_requirements_runtime.py`) fails when a requirement is not pinned in it.

`python3 app/check_payload.py` runs a built payload the way the shell does and checks the ready line, `runtime.json`, the served UI, health, the offline embedding model and a clean stop.

A debug build that finds no `python/bin/python3` runs against the checkout: `local-server/.venv`, `local-server/desktop_entry.py` and `ux/dist`. A release build never does. The logic and its tests are in `src-tauri/src/payload.rs`.

## Build the release app and DMG

```bash
cd app && npm ci          # once: the Tauri CLI
./build_release.sh        # or --skip-payload to reuse the payload in app/payload
```

It builds the payload, ad-hoc signs every Mach-O file in it (`.so`, `.dylib`, executables; Tauri leaves the files in Resources alone), runs `tauri build --bundles app,dmg` (which signs the app over them: `bundle.macOS.signingIdentity` is `-`), then runs `codesign --verify --deep --strict` and prints the app and DMG sizes and the file count.

There is no size limit. On each release, watch the app size and the download (DMG) size, and look for unused dependencies and files that can be removed. Embeddings run on onnxruntime, not PyTorch ([#1880](https://github.com/tinkermonkey/context-studio/issues/1880)); the biggest packages left are pyarrow, onnxruntime, scipy, DuckDB and gRPC.

Measured on 2026-12-13 (#1880, release build, Apple silicon, one MacBook; the numbers move with the payload and the machine). The "before" column is `main` at the commit before #1880, built the same way:

| What | Before #1880 (PyTorch) | After (onnxruntime) | Start-up target |
|---|---|---|---|
| App | 1583 MiB apparent size (`du -sA`), 36,414 files | 879 MiB, 21,867 files | none |
| DMG | 560 MiB | 371 MiB | none |

The DMGs were made from each .app with `hdiutil` at `zlib-level=9`, the format and level Tauri uses, because Tauri's own DMG step needs Finder to answer AppleScript and timed out here. The start-up times below were measured on 2026-12-02 (PR #1876), before the payload changed; they have not been measured again.

| What | Measured 2026-12-02 | Start-up target |
|---|---|---|
| First launch, no data folder: window shows the UI | 5.0 s | 10 s ([#1721](https://github.com/tinkermonkey/context-studio/issues/1721)) |
| Warm launches | 3.6 s and 4.2 s | 10 s |

The start-up times are `ui-loaded` in `startup-timings.log`. The output is `src-tauri/target/release/bundle/macos/Context Studio.app` and `.../dmg/Context Studio_0.4.4_aarch64.dmg`.

A Developer ID later means setting `APPLE_SIGNING_IDENTITY` (and the notarization variables) and signing the payload with that identity in the script's signing step; nothing else changes.

The release profile builds the proc-macro libraries without `strip` (`Cargo.toml`): with Xcode 27's `strip`, rustc 1.88 could not load them.

## Run it from the checkout

```bash
# once: the venv for local-server/ (the README's "Install and start"; from a worktree: ./dev.sh --worktree --setup)
(cd ux && npm ci && npm run build)   # the UI the server serves
cd app && npm ci               # the Tauri CLI
cd src-tauri && cargo run      # or: npm run tauri dev
```

## Which folders each build uses

A debug build is a different app from the release build, so a dev run never reads or writes the installed app's workspace.

| Build | Bundle identifier | Data | Logs |
|---|---|---|---|
| Release (`tauri build`) | `com.tinkermonkey.contextstudio` | `~/Library/Application Support/com.tinkermonkey.contextstudio` | `~/Library/Logs/com.tinkermonkey.contextstudio` |
| Debug (`cargo run`, `tauri dev`, `tauri build --debug`) | `com.tinkermonkey.contextstudio.dev` | `~/Library/Application Support/com.tinkermonkey.contextstudio.dev` | `~/Library/Logs/com.tinkermonkey.contextstudio.dev` |

The identifier also names the single-instance lock and, for the web view, `~/Library/Caches/<identifier>` and `~/Library/WebKit/<identifier>`, so the two apps run side by side. Each build's data folder holds `config.json` (API keys, mode 0600), the databases, and `runtime.json` with the server's URL and MCP URL for MCP clients, since the port moves when 8765 is taken. The server copies a database before it migrates it to a newer schema. A debug build is called "Context Studio Dev". `build.rs` merges `src-tauri/dev-identity.conf.json` into the configuration of every debug build (unless `TAURI_CONFIG` is already set). `src-tauri/src/identity.rs` fails the shell's start, and `cargo test` (run in CI, on Linux), if a debug build has the release identifier or its folders, or a release build does not. macOS names the WebKit data and cache folders after the identifier in the bundle's `Info.plist`, which the Tauri CLI takes from the configuration it is given, not from what `build.rs` merges. Bundle a debug build with `npm run tauri -- build --debug --bundles app --config src-tauri/dev-identity.conf.json` (the app is then "Context Studio Dev.app"); the shell refuses to start from a bundle whose `Info.plist` identifier differs from the build's. `./dev.sh` and the QA instances are not the shell: they use `local-server/` and their own copies.

## Check it

```bash
cd app/src-tauri
cargo fmt --check && cargo clippy --all-targets && cargo test
```

CI runs these three on Linux (`ubuntu-latest`, with Tauri's Linux packages). Run `cargo test` on a Mac too when building the app.

`Cargo.lock` is committed. Rust 1.88 builds the locked versions; newer Tauri releases need a newer Rust.
