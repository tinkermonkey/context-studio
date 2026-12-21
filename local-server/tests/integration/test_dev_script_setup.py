"""Drive `dev.sh --worktree` against a scratch repo and worktree.

Most tests put a fake `uv` and a fake `npm` first on PATH: they record their
calls and make a venv whose python is this test's own interpreter, so the tests
need no network and no managed Python. One test uses the real uv.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

DEV_SH = Path(__file__).resolve().parents[3] / "dev.sh"

pytestmark = pytest.mark.skipif(
    not all(shutil.which(tool) for tool in ("bash", "git", "curl")),
    reason="dev.sh needs bash, git and curl",
)

# The version this test runs on, which the scratch repos pin.
RUNNING_PYTHON = f"{sys.version_info.major}.{sys.version_info.minor}"

LOCKFILE = {
    "packages": {
        "": {},
        "node_modules/react": {"version": "19.0.0"},
        "node_modules/@scope/pkg": {"version": "2.1.0"},
        "node_modules/fsevents": {"version": "2.3.3", "optional": True},
    }
}


def run(
    *args: str, cwd: Path, env: dict[str, str] | None = None
) -> "subprocess.CompletedProcess[str]":
    """Run a command and return its result without raising."""
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, env=env)


def make_repos(tmp_path: Path, pinned: str) -> tuple[Path, Path]:
    """A scratch main checkout pinning Python `pinned`, with no venv, and a worktree of it."""
    main = tmp_path / "main"
    (main / "local-server").mkdir(parents=True)
    (main / "ux").mkdir()
    for name in ("requirements.txt", "requirements-dev.txt", "constraints.txt"):
        (main / "local-server" / name).write_text("")
    (main / "local-server" / ".python-version").write_text(f"{pinned}\n")
    (main / "ux" / "package-lock.json").write_text(json.dumps(LOCKFILE))
    shutil.copy(DEV_SH, main / "dev.sh")
    # The real repo's .gitignore line: a worktree's config.json is never tracked
    (main / ".gitignore").write_text("local-server/config.json\n")
    run("git", "init", "-q", "-b", "main", cwd=main)
    run("git", "add", ".", cwd=main)
    run("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init", cwd=main)
    worktree = tmp_path / "wt"
    result = run("git", "worktree", "add", "-q", str(worktree), "-b", "feature", cwd=main)
    assert result.returncode == 0, result.stderr
    return main, worktree


@pytest.fixture
def repos(tmp_path: Path) -> tuple[Path, Path]:
    """A scratch main checkout pinning the running Python, and a worktree of it."""
    return make_repos(tmp_path, RUNNING_PYTHON)


def fake_venv(venv: Path, script: str) -> None:
    """A venv whose bin/python is a shell script."""
    (venv / "bin").mkdir(parents=True)
    python = venv / "bin" / "python"
    python.write_text(f"#!/bin/sh\n{script}\n")
    python.chmod(0o755)


def running_python_venv(venv: Path) -> None:
    """A venv whose python is the interpreter running this test."""
    fake_venv(venv, f'exec {sys.executable} "$@"')


def executable(path: Path, text: str) -> None:
    path.write_text(text)
    path.chmod(0o755)


class Tools:
    """A bin directory with a fake uv and npm, and the environment that puts it first on PATH."""

    def __init__(self, tmp_path: Path, *, uv: bool = True, npm: bool = True):
        self.bin = tmp_path / "bin"
        self.bin.mkdir()
        self.uv_calls = tmp_path / "uv-calls"
        self.npm_calls = tmp_path / "npm-calls"
        self.fail_marker = tmp_path / "uv-fails"
        self.env = {"PATH": f"{self.bin}:/usr/bin:/bin:/usr/local/bin", "HOME": str(tmp_path)}
        if uv:
            # `uv venv ... <path>` makes a venv running this test's Python; the
            # marker files make the venv or the install fail.
            executable(
                self.bin / "uv",
                f"""#!/bin/sh
echo "$@" >> {self.uv_calls}
case "$1" in
  venv)
    [ -e {self.fail_marker}-venv ] && exit 1
    for last; do :; done
    mkdir -p "$last/bin"
    printf '#!/bin/sh\\nexec {sys.executable} "$@"\\n' > "$last/bin/python"
    chmod +x "$last/bin/python"
    ;;
  pip)
    [ -e {self.fail_marker}-install ] && exit 1
    ;;
esac
exit 0
""",
            )
        if npm:
            executable(self.bin / "npm", f'#!/bin/sh\necho "$@" >> {self.npm_calls}\n')

    def uv_lines(self) -> list[str]:
        return self.uv_calls.read_text().splitlines() if self.uv_calls.exists() else []

    @property
    def npm_ran(self) -> bool:
        return self.npm_calls.exists()


@pytest.fixture
def tools(tmp_path: Path) -> Tools:
    return Tools(tmp_path)


def setup(worktree: Path, tools: Tools, *args: str) -> "subprocess.CompletedProcess[str]":
    return run("./dev.sh", "--worktree", "--setup", *args, cwd=worktree, env=tools.env)


def venv_python_version(venv: Path) -> str:
    """The major.minor version the venv's interpreter runs."""
    result = run(
        str(venv / "bin" / "python"),
        "-c",
        'import sys; print("%d.%d" % sys.version_info[:2])',
        cwd=venv,
    )
    return result.stdout.strip()


# --- the worktree's own venv (#2159) -------------------------------------------------------


def test_setup_builds_the_worktrees_own_venv_with_uv_and_the_constraints(repos, tools):
    main, worktree = repos
    result = setup(worktree, tools, "--backend-only")
    assert result.returncode == 0, result.stderr
    venv = worktree / "local-server" / ".venv"
    assert venv.is_dir() and not venv.is_symlink()
    assert not (main / "local-server" / ".venv").exists()
    create, install = tools.uv_lines()
    assert create == f"venv -q --seed --managed-python --python {RUNNING_PYTHON} {venv}"
    server = worktree / "local-server"
    assert install == (
        f"pip install -q --python {venv}/bin/python -c {server}/constraints.txt"
        f" -r {server}/requirements.txt -r {server}/requirements-dev.txt"
    )
    assert "building its own" in result.stdout


def test_setup_leaves_the_main_checkouts_venv_alone(repos, tools):
    main, worktree = repos
    main_venv = main / "local-server" / ".venv"
    fake_venv(main_venv, "echo 3.1")
    before = (main_venv / "bin" / "python").read_text()
    result = setup(worktree, tools, "--backend-only")
    assert result.returncode == 0, result.stderr
    assert (main_venv / "bin" / "python").read_text() == before
    assert not (worktree / "local-server" / ".venv").is_symlink()


def test_setup_replaces_the_link_an_earlier_version_made(repos, tools):
    main, worktree = repos
    main_venv = main / "local-server" / ".venv"
    running_python_venv(main_venv)
    (worktree / "local-server" / ".venv").symlink_to(main_venv)
    result = setup(worktree, tools, "--backend-only")
    assert result.returncode == 0, result.stderr
    venv = worktree / "local-server" / ".venv"
    assert venv.is_dir() and not venv.is_symlink()
    assert (main_venv / "bin" / "python").exists(), "the main checkout's venv must survive"
    assert "a link to" in result.stdout and "replacing it" in result.stdout
    assert len(tools.uv_lines()) == 2


def test_setup_keeps_a_venv_of_its_own_and_says_so(repos, tools):
    _, worktree = repos
    running_python_venv(worktree / "local-server" / ".venv")
    result = setup(worktree, tools, "--backend-only")
    assert result.returncode == 0, result.stderr
    assert "its own venv, kept" in result.stdout
    # Nothing is rebuilt; the requirements are installed again, which is a no-op when they match.
    (install,) = tools.uv_lines()
    assert install.startswith("pip install")


def test_setup_installs_requirements_a_kept_venv_lacks_and_stops_when_that_fails(repos, tools):
    _, worktree = repos
    running_python_venv(worktree / "local-server" / ".venv")
    tools.fail_marker.with_name("uv-fails-install").write_text("")
    result = setup(worktree, tools, "--backend-only")
    assert result.returncode != 0
    assert "installing the requirements into local-server/.venv failed" in result.stderr
    assert (worktree / "local-server" / ".venv" / "bin" / "python").exists(), "the venv is kept"


def test_setup_keeps_a_venv_of_its_own_when_uv_is_missing_and_says_it_did_not_check(
    repos, tmp_path
):
    _, worktree = repos
    running_python_venv(worktree / "local-server" / ".venv")
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path)}
    result = run("./dev.sh", "--worktree", "--setup", "--backend-only", cwd=worktree, env=env)
    assert result.returncode == 0, result.stderr
    assert "not checked against requirements.txt" in result.stdout


def test_setup_refuses_a_venv_on_another_python(repos, tools):
    _, worktree = repos
    fake_venv(worktree / "local-server" / ".venv", "echo 3.1")
    result = setup(worktree, tools, "--backend-only")
    assert result.returncode != 0
    assert (
        f"runs Python 3.1, but local-server/.python-version pins {RUNNING_PYTHON}" in result.stderr
    )
    assert str((worktree / "local-server" / ".venv").resolve()) in result.stderr


def test_setup_refuses_a_venv_whose_python_is_gone(repos, tools):
    _, worktree = repos
    fake_venv(worktree / "local-server" / ".venv", "exit 1")
    result = setup(worktree, tools, "--backend-only")
    assert result.returncode != 0
    assert "no working Python" in result.stderr


def test_setup_names_what_to_install_when_uv_cannot_make_the_pinned_python(tmp_path):
    main, worktree = make_repos(tmp_path, "3.99")
    tools = Tools(tmp_path)
    tools.fail_marker.with_name("uv-fails-venv").write_text("")
    result = setup(worktree, tools, "--backend-only")
    assert result.returncode != 0
    assert "Python 3.99" in result.stderr
    assert "uv python install 3.99" in result.stderr
    assert not (worktree / "local-server" / ".venv").exists()


def test_setup_names_how_to_install_uv_when_it_is_missing(repos, tmp_path):
    _, worktree = repos
    tools = Tools(tmp_path, uv=False)
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path)}
    result = run("./dev.sh", "--worktree", "--setup", "--backend-only", cwd=worktree, env=env)
    assert result.returncode != 0
    assert "missing uv" in result.stderr
    assert "https://docs.astral.sh/uv/" in result.stderr
    assert not (worktree / "local-server" / ".venv").exists()
    assert tools.uv_lines() == []


def test_setup_removes_the_partial_venv_when_the_install_fails(repos, tools):
    _, worktree = repos
    tools.fail_marker.with_name("uv-fails-install").write_text("")
    result = setup(worktree, tools, "--backend-only")
    assert result.returncode != 0
    assert "removed the partial local-server/.venv" in result.stderr
    assert not (worktree / "local-server" / ".venv").exists()


def test_setup_stops_before_installing_when_disk_is_full(repos, tools):
    _, worktree = repos
    executable(
        tools.bin / "df",
        "#!/bin/sh\necho 'Filesystem 1024-blocks Used Available Capacity Mounted'\n"
        "echo '/dev/x 100 99 1 99% /'\n",
    )
    result = setup(worktree, tools, "--backend-only")
    assert result.returncode != 0
    assert "free" in result.stderr
    assert not (worktree / "local-server" / ".venv").exists()
    assert tools.uv_lines() == []


def test_teardown_removes_the_venv_setup_built(repos, tools):
    _, worktree = repos
    assert setup(worktree, tools, "--backend-only").returncode == 0
    result = run("./dev.sh", "--worktree", "--teardown", cwd=worktree, env=tools.env)
    assert result.returncode == 0, result.stderr
    assert not (worktree / "local-server" / ".venv").exists()
    assert not (worktree / ".qa-instance").exists()


def test_stop_keeps_the_venv(repos, tools):
    _, worktree = repos
    assert setup(worktree, tools, "--backend-only").returncode == 0
    result = run("./dev.sh", "--worktree", "--stop", cwd=worktree, env=tools.env)
    assert result.returncode == 0, result.stderr
    assert (worktree / "local-server" / ".venv" / "bin" / "python").exists()
    assert "kept the venv" in result.stdout


@pytest.mark.skipif(not shutil.which("uv"), reason="needs the real uv")
def test_setup_builds_a_working_venv_with_the_real_uv(repos):
    _, worktree = repos
    found = run("uv", "python", "find", "--managed-python", RUNNING_PYTHON, cwd=worktree)
    if found.returncode != 0:
        pytest.skip(f"uv has no managed Python {RUNNING_PYTHON} installed")
    result = run("./dev.sh", "--worktree", "--setup", "--backend-only", cwd=worktree)
    assert result.returncode == 0, result.stderr
    venv = worktree / "local-server" / ".venv"
    assert not venv.is_symlink()
    assert venv_python_version(venv) == RUNNING_PYTHON


def test_backend_only_skips_node_modules(repos, tools):
    _, worktree = repos
    result = setup(worktree, tools, "--backend-only")
    assert result.returncode == 0, result.stderr
    assert not (worktree / "ux" / "node_modules").exists()


def test_backend_only_needs_setup(repos, tools):
    _, worktree = repos
    result = run("./dev.sh", "--worktree", "--backend-only", cwd=worktree, env=tools.env)
    assert result.returncode != 0
    assert "--setup" in result.stderr


# --- node_modules checked against the lockfile (#2160) --------------------------------------


def install_record(node_modules: Path, versions: dict[str, str]) -> None:
    """The .package-lock.json npm writes last, listing what it installed."""
    node_modules.mkdir(parents=True, exist_ok=True)
    packages = {f"node_modules/{name}": {"version": v} for name, v in versions.items()}
    (node_modules / ".package-lock.json").write_text(json.dumps({"packages": packages}))
    for name in versions:
        (node_modules / name).mkdir(parents=True, exist_ok=True)
        (node_modules / name / "package.json").write_text("{}")


CURRENT = {"react": "19.0.0", "@scope/pkg": "2.1.0"}
STALE = {"react": "18.3.1", "@scope/pkg": "2.1.0"}


def setup_with_venv(repos, tools: Tools) -> "subprocess.CompletedProcess[str]":
    """Run --setup in a worktree that already has its venv (so only node_modules is in play)."""
    running_python_venv(repos[1] / "local-server" / ".venv")
    return setup(repos[1], tools)


def test_setup_links_a_finished_node_modules_that_matches_the_lockfile(repos, tools):
    main, worktree = repos
    install_record(main / "ux" / "node_modules", CURRENT)
    result = setup_with_venv(repos, tools)
    assert result.returncode == 0, result.stderr
    assert not tools.npm_ran
    assert (worktree / "ux" / "node_modules" / "react").is_symlink()
    assert "linked per package to the main checkout's" in result.stdout


def test_setup_runs_npm_ci_when_the_main_node_modules_is_half_installed(repos, tools):
    main, worktree = repos
    install_record(main / "ux" / "node_modules", CURRENT)
    (main / "ux" / "node_modules" / "@babel" / "code-frame").mkdir(parents=True)
    result = setup_with_venv(repos, tools)
    assert result.returncode == 0, result.stderr
    assert tools.npm_ran
    assert not (worktree / "ux" / "node_modules" / "react").is_symlink()


def test_setup_runs_npm_ci_when_the_main_node_modules_is_stale(repos, tools):
    main, worktree = repos
    install_record(main / "ux" / "node_modules", STALE)
    result = setup_with_venv(repos, tools)
    assert result.returncode == 0, result.stderr
    assert tools.npm_ran
    assert not (worktree / "ux" / "node_modules" / "react").is_symlink()


def test_setup_says_a_real_node_modules_matches_and_keeps_it(repos, tools):
    _, worktree = repos
    install_record(worktree / "ux" / "node_modules", CURRENT)
    result = setup_with_venv(repos, tools)
    assert result.returncode == 0, result.stderr
    assert "ux/node_modules: a real directory, matches package-lock.json, kept" in result.stdout
    assert not tools.npm_ran


def test_setup_catches_a_stale_real_node_modules_and_reinstalls(repos, tools):
    _, worktree = repos
    install_record(worktree / "ux" / "node_modules", STALE)
    result = setup_with_venv(repos, tools)
    assert result.returncode == 0, result.stderr
    assert "a real directory, does not match package-lock.json" in result.stdout
    assert "node_modules/react is 18.3.1, package-lock.json pins 19.0.0" in result.stdout
    assert "linked by an earlier run" not in result.stdout
    assert tools.npm_ran
    assert not (worktree / "ux" / "node_modules" / "react").exists()


def test_setup_catches_a_node_modules_missing_a_pinned_package(repos, tools):
    _, worktree = repos
    install_record(worktree / "ux" / "node_modules", {"react": "19.0.0"})
    result = setup_with_venv(repos, tools)
    assert "node_modules/@scope/pkg is not installed" in result.stdout
    assert tools.npm_ran


def test_setup_catches_a_node_modules_with_no_install_record(repos, tools):
    _, worktree = repos
    (worktree / "ux" / "node_modules" / "react").mkdir(parents=True)
    result = setup_with_venv(repos, tools)
    assert "no .package-lock.json" in result.stdout
    assert tools.npm_ran


def test_setup_says_a_node_modules_link_is_a_link_and_replaces_it_when_stale(repos, tools):
    main, worktree = repos
    main_nm = main / "ux" / "node_modules"
    install_record(main_nm, STALE)
    (worktree / "ux" / "node_modules").symlink_to(main_nm)
    result = setup_with_venv(repos, tools)
    assert result.returncode == 0, result.stderr
    assert f"a link to {main_nm}" in result.stdout
    assert tools.npm_ran
    assert (main_nm / "react" / "package.json").exists(), "the main checkout's install must survive"
    assert not (worktree / "ux" / "node_modules").is_symlink()


def test_setup_replaces_per_package_links_that_went_stale(repos, tools):
    main, worktree = repos
    main_nm = main / "ux" / "node_modules"
    install_record(main_nm, CURRENT)
    assert setup_with_venv(repos, tools).returncode == 0
    assert (worktree / "ux" / "node_modules" / "react").is_symlink()
    install_record(main_nm, STALE)  # the main checkout moves on to other versions
    (worktree / "ux" / "node_modules" / ".package-lock.json").unlink()
    (worktree / "ux" / "node_modules" / ".package-lock.json").symlink_to(
        main_nm / ".package-lock.json"
    )
    result = setup(worktree, tools)
    assert "a folder of per-package links to the main checkout" in result.stdout
    assert "does not match package-lock.json" in result.stdout
    assert tools.npm_ran
    assert (main_nm / "react" / "package.json").exists()


def test_setup_says_per_package_links_still_match(repos, tools):
    main, worktree = repos
    install_record(main / "ux" / "node_modules", CURRENT)
    assert setup_with_venv(repos, tools).returncode == 0
    result = setup(worktree, tools)
    assert result.returncode == 0, result.stderr
    assert "a folder of per-package links to the main checkout" in result.stdout
    assert "matches package-lock.json, kept" in result.stdout
    assert not tools.npm_ran


def test_setup_names_npm_when_node_modules_needs_installing_and_npm_is_missing(repos, tmp_path):
    _, worktree = repos
    tools = Tools(tmp_path, npm=False)
    install_record(worktree / "ux" / "node_modules", STALE)
    result = setup_with_venv(repos, tools)
    assert result.returncode != 0
    assert "missing npm" in result.stderr


# --- --from-workspace with no workspace database, and a failed start (#2162) ----------------


def start_ready_worktree(repos, tools: Tools) -> None:
    """A worktree with a venv and a matching node_modules (with a vite), so a start gets to its databases."""
    main, worktree = repos
    nm = worktree / "ux" / "node_modules"
    install_record(nm, CURRENT)
    (nm / ".bin").mkdir()
    executable(nm / ".bin" / "vite", "#!/bin/sh\nexit 0\n")
    running_python_venv(worktree / "local-server" / ".venv")


def start(worktree: Path, tools: Tools, *args: str) -> "subprocess.CompletedProcess[str]":
    return run("./dev.sh", "--worktree", *args, cwd=worktree, env=tools.env)


def instance_files(worktree: Path) -> list[str]:
    """What is left in .qa-instance/ (nothing, or only the record of what setup made)."""
    state_dir = worktree / ".qa-instance"
    return sorted(p.name for p in state_dir.iterdir()) if state_dir.exists() else []


@pytest.mark.skipif(not shutil.which("sqlite3"), reason="--from-workspace needs sqlite3")
def test_from_workspace_without_a_database_says_so_and_leaves_nothing_behind(repos, tools):
    _, worktree = repos
    start_ready_worktree(repos, tools)
    result = start(worktree, tools, "--from-workspace")
    assert result.returncode != 0
    assert "the main checkout has no local.db" in result.stderr
    assert "./dev.sh --worktree for fresh databases" in result.stderr
    assert instance_files(worktree) in ([], ["links"])
    # The next run is not refused on what this one left.
    again = start(worktree, tools, "--from-workspace")
    assert "left from an earlier instance" not in again.stderr
    assert "the main checkout has no local.db" in again.stderr


@pytest.mark.skipif(not shutil.which("sqlite3"), reason="--from-workspace needs sqlite3")
def test_a_failed_start_removes_the_instance_files_and_keeps_the_setup(repos, tools):
    main, worktree = repos
    start_ready_worktree(repos, tools)
    # A workspace database to copy; the scratch repo has no migrations script, so the start fails after the copy.
    run("sqlite3", str(main / "local-server" / "local.db"), "create table t (a);", cwd=main)
    result = start(worktree, tools, "--from-workspace")
    assert result.returncode != 0
    assert "migration failed" in result.stderr
    assert instance_files(worktree) in ([], ["links"])
    assert (worktree / "local-server" / ".venv" / "bin" / "python").exists()
    assert (worktree / "ux" / "node_modules").is_dir()
    again = start(worktree, tools, "--from-workspace")
    assert "left from an earlier instance" not in again.stderr
    assert "migration failed" in again.stderr


def test_a_start_refused_for_an_earlier_instance_keeps_that_instance(repos, tools):
    _, worktree = repos
    state_dir = worktree / ".qa-instance"
    state_dir.mkdir()
    (state_dir / "state").write_text("BACKEND_PORT=8010\n")
    result = start(worktree, tools)
    assert result.returncode != 0
    assert "left from an earlier instance" in result.stderr
    assert (state_dir / "state").exists()


def test_teardown_names_each_thing_it_removes_once_after_a_reinstall(repos, tools):
    _, worktree = repos
    install_record(worktree / "ux" / "node_modules", STALE)
    assert setup_with_venv(repos, tools).returncode == 0
    assert setup(worktree, tools).returncode == 0
    result = run("./dev.sh", "--worktree", "--teardown", cwd=worktree, env=tools.env)
    assert result.returncode == 0, result.stderr
    assert result.stdout.count("removed ux/node_modules") == 1


# --- the main checkout's Anthropic key (#2237) ---------------------------------------------

KEY = "sk-ant-test-0123456789"


def write_config(folder: Path, config: dict) -> Path:
    path = folder / "local-server" / "config.json"
    path.write_text(json.dumps(config))
    return path


def test_setup_creates_the_worktrees_config_with_the_main_checkouts_key(repos, tools):
    main, worktree = repos
    write_config(main, {"llm": {"anthropic_api_key": KEY}, "server": {"port": 9999}})
    result = setup(worktree, tools, "--backend-only")
    assert result.returncode == 0, result.stderr
    config = json.loads((worktree / "local-server" / "config.json").read_text())
    assert config == {"llm": {"anthropic_api_key": KEY}}, "only the key is carried over"
    assert (worktree / "local-server" / "config.json").stat().st_mode & 0o077 == 0
    assert "created with the main checkout's Anthropic key" in result.stdout
    assert KEY not in result.stdout + result.stderr


def test_the_carried_key_is_not_something_git_tracks(repos, tools):
    main, worktree = repos
    write_config(main, {"llm": {"anthropic_api_key": KEY}})
    assert setup(worktree, tools, "--backend-only").returncode == 0
    ignored = run("git", "check-ignore", "-q", "local-server/config.json", cwd=worktree)
    assert ignored.returncode == 0
    untracked = run("git", "status", "--porcelain", "--untracked-files=all", cwd=worktree)
    assert "config.json" not in untracked.stdout


def test_the_real_repo_ignores_config_json_in_a_worktree():
    result = run("git", "check-ignore", "-q", "local-server/config.json", cwd=DEV_SH.parent)
    assert result.returncode == 0


def test_setup_fills_a_blank_key_and_keeps_the_rest_of_the_worktrees_config(repos, tools):
    main, worktree = repos
    write_config(main, {"llm": {"anthropic_api_key": KEY}})
    write_config(worktree, {"llm": {"anthropic_api_key": ""}, "server": {"port": 8123}})
    result = setup(worktree, tools, "--backend-only")
    assert result.returncode == 0, result.stderr
    config = json.loads((worktree / "local-server" / "config.json").read_text())
    assert config == {"llm": {"anthropic_api_key": KEY}, "server": {"port": 8123}}
    assert "blank Anthropic key filled" in result.stdout


def test_setup_keeps_a_key_the_worktree_already_has(repos, tools):
    main, worktree = repos
    write_config(main, {"llm": {"anthropic_api_key": KEY}})
    path = write_config(worktree, {"llm": {"anthropic_api_key": "sk-ant-own"}})
    result = setup(worktree, tools, "--backend-only")
    assert result.returncode == 0, result.stderr
    assert json.loads(path.read_text()) == {"llm": {"anthropic_api_key": "sk-ant-own"}}
    assert "already has an Anthropic key, kept" in result.stdout


@pytest.mark.parametrize(
    "main_config",
    [None, {}, {"llm": {"anthropic_api_key": ""}}, {"llm": {"anthropic_api_key": None}}],
)
def test_setup_says_so_and_carries_on_when_the_main_checkout_has_no_key(repos, tools, main_config):
    main, worktree = repos
    if main_config is not None:
        write_config(main, main_config)
    result = setup(worktree, tools, "--backend-only")
    assert result.returncode == 0, result.stderr
    assert not (worktree / "local-server" / "config.json").exists()
    assert "no Anthropic key to copy" in result.stdout or "has no Anthropic key" in result.stdout
    assert "CONFIG_PATH" in result.stdout


def test_setup_leaves_a_worktree_config_that_is_not_json_alone(repos, tools):
    main, worktree = repos
    write_config(main, {"llm": {"anthropic_api_key": KEY}})
    path = worktree / "local-server" / "config.json"
    path.write_text("{not json")
    result = setup(worktree, tools, "--backend-only")
    assert result.returncode == 0, result.stderr
    assert path.read_text() == "{not json"
    assert "not valid JSON" in result.stdout


def test_setup_copies_no_key_into_a_file_git_does_not_ignore(repos, tools):
    main, worktree = repos
    write_config(main, {"llm": {"anthropic_api_key": KEY}})
    (worktree / ".gitignore").write_text("")  # this worktree's checkout no longer ignores it
    result = setup(worktree, tools, "--backend-only")
    assert result.returncode == 0, result.stderr
    assert not (worktree / "local-server" / "config.json").exists()
    assert "git does not ignore it" in result.stdout


def test_teardown_removes_the_config_setup_created_but_not_one_it_found(repos, tools):
    main, worktree = repos
    write_config(main, {"llm": {"anthropic_api_key": KEY}})
    assert setup(worktree, tools, "--backend-only").returncode == 0
    teardown = run("./dev.sh", "--worktree", "--teardown", cwd=worktree, env=tools.env)
    assert teardown.returncode == 0, teardown.stderr
    assert not (worktree / "local-server" / "config.json").exists()
    assert "removed local-server/config.json" in teardown.stdout

    own = write_config(worktree, {"llm": {"anthropic_api_key": ""}})
    assert setup(worktree, tools, "--backend-only").returncode == 0
    assert run("./dev.sh", "--worktree", "--teardown", cwd=worktree, env=tools.env).returncode == 0
    assert own.exists(), "a config the developer made is not setup's to remove"


def qa_config(worktree: Path, main: Path) -> "subprocess.CompletedProcess[str]":
    """Run dev.sh's write_config on its own, as a QA instance's start does after setup."""
    state_dir = worktree / ".qa-instance"
    script = worktree / "write-config.sh"
    functions = [
        line
        for name in ("is_recorded", "write_config")
        for line in re.findall(
            rf"^{name}\(\) \{{.*?^\}}$|^{name}\(\) \{{.*\}}$", DEV_SH.read_text(), re.M | re.S
        )
    ]
    script.write_text(
        "\n".join(
            [
                f"MAIN={main}; SERVER_DIR={worktree}/local-server; STATE_DIR={state_dir}",
                f"LINKS_FILE={state_dir}/links; from_workspace=false",
                *functions,
                "write_config 8010 3110",
            ]
        )
    )
    return run("bash", str(script), cwd=worktree)


def test_a_qa_instance_runs_on_the_main_checkouts_config_not_the_key_only_one(repos, tools):
    main, worktree = repos
    write_config(main, {"llm": {"anthropic_api_key": KEY}, "decision_models": {"x": 1}})
    assert setup(worktree, tools, "--backend-only").returncode == 0
    result = qa_config(worktree, main)
    assert result.returncode == 0, result.stderr
    config = json.loads((worktree / ".qa-instance" / "config.json").read_text())
    assert config["decision_models"] == {"x": 1} and config["llm"]["anthropic_api_key"] == KEY
    assert "differs and was not used" not in result.stdout


def test_a_qa_instance_still_runs_on_a_worktree_config_the_developer_made(repos, tools):
    main, worktree = repos
    write_config(main, {"llm": {"anthropic_api_key": KEY}, "decision_models": {"x": 1}})
    write_config(
        worktree, {"llm": {"anthropic_api_key": "sk-ant-own"}, "decision_models": {"y": 2}}
    )
    assert setup(worktree, tools, "--backend-only").returncode == 0
    assert qa_config(worktree, main).returncode == 0
    config = json.loads((worktree / ".qa-instance" / "config.json").read_text())
    assert config["decision_models"] == {"y": 2}
