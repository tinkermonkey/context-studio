"""Drive `dev.sh --worktree --setup` against a scratch repo and worktree."""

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

# The version this test runs on: dev.sh can find it (through uv or on PATH).
RUNNING_PYTHON = f"{sys.version_info.major}.{sys.version_info.minor}"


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
    (main / "ux" / "package-lock.json").write_text("{}")
    shutil.copy(DEV_SH, main / "dev.sh")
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


def venv_python_version(venv: Path) -> str:
    """The major.minor version the venv's interpreter runs."""
    result = run(
        str(venv / "bin" / "python"),
        "-c",
        'import sys; print("%d.%d" % sys.version_info[:2])',
        cwd=venv,
    )
    return result.stdout.strip()


def test_setup_builds_the_venv_once_in_main_and_links_it(repos):
    main, worktree = repos
    result = run("./dev.sh", "--worktree", "--setup", "--backend-only", cwd=worktree)
    assert result.returncode == 0, result.stderr
    link = worktree / "local-server" / ".venv"
    assert link.is_symlink()
    assert link.resolve() == (main / "local-server" / ".venv").resolve()
    assert venv_python_version(main / "local-server" / ".venv") == RUNNING_PYTHON


def test_setup_names_what_to_install_when_the_pinned_python_is_missing(tmp_path):
    main, worktree = make_repos(tmp_path, "3.99")
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path)}
    result = run("./dev.sh", "--worktree", "--setup", "--backend-only", cwd=worktree, env=env)
    assert result.returncode != 0
    assert "Python 3.99" in result.stderr
    assert "uv python install 3.99" in result.stderr
    assert not (main / "local-server" / ".venv").exists()


def fake_venv(venv: Path, script: str) -> None:
    """A venv whose bin/python is a shell script."""
    (venv / "bin").mkdir(parents=True)
    python = venv / "bin" / "python"
    python.write_text(f"#!/bin/sh\n{script}\n")
    python.chmod(0o755)


def test_setup_refuses_a_venv_on_another_python(repos):
    main, worktree = repos
    fake_venv(main / "local-server" / ".venv", "echo 3.1")
    result = run("./dev.sh", "--worktree", "--setup", "--backend-only", cwd=worktree)
    assert result.returncode != 0
    assert (
        f"runs Python 3.1, but local-server/.python-version pins {RUNNING_PYTHON}" in result.stderr
    )
    assert str((main / "local-server" / ".venv").resolve()) in result.stderr


def test_setup_refuses_a_venv_whose_python_is_gone(repos):
    main, worktree = repos
    fake_venv(main / "local-server" / ".venv", "exit 1")
    result = run("./dev.sh", "--worktree", "--setup", "--backend-only", cwd=worktree)
    assert result.returncode != 0
    assert "no working Python" in result.stderr


def test_backend_only_skips_node_modules(repos):
    _, worktree = repos
    result = run("./dev.sh", "--worktree", "--setup", "--backend-only", cwd=worktree)
    assert result.returncode == 0, result.stderr
    assert not (worktree / "ux" / "node_modules").exists()


def test_setup_stops_before_installing_when_disk_is_full(repos, tmp_path):
    main, worktree = repos
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    df = fake_bin / "df"
    df.write_text(
        "#!/bin/sh\necho 'Filesystem 1024-blocks Used Available Capacity Mounted'\necho '/dev/x 100 99 1 99% /'\n"
    )
    df.chmod(0o755)
    env = {"PATH": f"{fake_bin}:/usr/bin:/bin:/usr/local/bin", "HOME": str(tmp_path)}
    result = run("./dev.sh", "--worktree", "--setup", "--backend-only", cwd=worktree, env=env)
    assert result.returncode != 0
    assert "free" in result.stderr
    assert not (main / "local-server" / ".venv").exists()
    assert not (worktree / "local-server" / ".venv").exists()


def test_backend_only_needs_setup(repos):
    _, worktree = repos
    result = run("./dev.sh", "--worktree", "--backend-only", cwd=worktree)
    assert result.returncode != 0
    assert "--setup" in result.stderr


def setup_with_main_node_modules(repos, tmp_path: Path, packages: dict[str, bool]):
    """Run --setup with a fake `npm` and a main node_modules holding `packages`.

    `packages` maps a package name to whether it has a file in it (False leaves an
    empty folder, as a half-finished install does). The main checkout's install is
    marked finished with .package-lock.json. Returns the result and whether `npm ci`
    ran."""
    main, worktree = repos
    nm = main / "ux" / "node_modules"
    nm.mkdir()
    (nm / ".package-lock.json").write_text("{}")
    for name, filled in packages.items():
        (nm / name).mkdir(parents=True)
        if filled:
            (nm / name / "package.json").write_text("{}")
    (main / "local-server" / ".venv").mkdir()
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    npm = fake_bin / "npm"
    npm.write_text(f'#!/bin/sh\necho "$@" >> {tmp_path}/npm-calls\n')
    npm.chmod(0o755)
    env = {"PATH": f"{fake_bin}:/usr/bin:/bin:/usr/local/bin", "HOME": str(tmp_path)}
    # Reuse the venv the setup would otherwise build: a fake one running the test's Python.
    fake_venv(main / "local-server" / ".venv", f'exec {sys.executable} "$@"')
    result = run("./dev.sh", "--worktree", "--setup", cwd=worktree, env=env)
    return result, (tmp_path / "npm-calls").exists()


def test_setup_links_a_finished_node_modules(repos, tmp_path):
    result, npm_ran = setup_with_main_node_modules(repos, tmp_path, {"react": True})
    assert result.returncode == 0, result.stderr
    assert not npm_ran
    assert (repos[1] / "ux" / "node_modules" / "react").is_symlink()


def test_setup_runs_npm_ci_when_the_main_node_modules_is_half_installed(repos, tmp_path):
    result, npm_ran = setup_with_main_node_modules(
        repos, tmp_path, {"react": True, "@babel/code-frame": False}
    )
    assert result.returncode == 0, result.stderr
    assert npm_ran
    assert "half-installed" in result.stdout
    assert not (repos[1] / "ux" / "node_modules" / "react").is_symlink()
