"""Drive `dev.sh --worktree --setup` against a scratch repo and worktree."""

import shutil
import subprocess
from pathlib import Path

import pytest

DEV_SH = Path(__file__).resolve().parents[3] / "dev.sh"

pytestmark = pytest.mark.skipif(
    not all(shutil.which(tool) for tool in ("bash", "git", "curl", "python3")),
    reason="dev.sh needs bash, git, curl and python3",
)


def run(
    *args: str, cwd: Path, env: dict[str, str] | None = None
) -> "subprocess.CompletedProcess[str]":
    """Run a command and return its result without raising."""
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, env=env)


@pytest.fixture
def repos(tmp_path: Path) -> tuple[Path, Path]:
    """A scratch main checkout with no venv and a worktree of it."""
    main = tmp_path / "main"
    (main / "local-server").mkdir(parents=True)
    (main / "ux").mkdir()
    for name in ("requirements.txt", "requirements-dev.txt"):
        (main / "local-server" / name).write_text("")
    (main / "ux" / "package-lock.json").write_text("{}")
    shutil.copy(DEV_SH, main / "dev.sh")
    run("git", "init", "-q", "-b", "main", cwd=main)
    run("git", "add", ".", cwd=main)
    run("git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init", cwd=main)
    worktree = tmp_path / "wt"
    result = run("git", "worktree", "add", "-q", str(worktree), "-b", "feature", cwd=main)
    assert result.returncode == 0, result.stderr
    return main, worktree


def test_setup_builds_the_venv_once_in_main_and_links_it(repos):
    main, worktree = repos
    result = run("./dev.sh", "--worktree", "--setup", "--backend-only", cwd=worktree)
    assert result.returncode == 0, result.stderr
    link = worktree / "local-server" / ".venv"
    assert link.is_symlink()
    assert link.resolve() == (main / "local-server" / ".venv").resolve()
    assert (main / "local-server" / ".venv" / "bin" / "python").exists()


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
