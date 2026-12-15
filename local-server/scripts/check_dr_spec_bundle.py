"""
Check that the dr-spec demo bundle still matches the DR spec (#2199).

Runs DR's own `spec/tools/src/spec-to-bundle.ts check` on datafiles/dr_spec.bundle.json against a
checkout of the Documentation Robotics repository, and compares the checkout's spec version with
the one datafiles/dr_spec.source.json records. It needs that checkout (CI has none), so it is a
dev-script check: run it before a release and after DR's spec changes. Exits 1 on any difference.

Usage (from local-server/):
    python scripts/check_dr_spec_bundle.py [--dr-repo ~/workspace/documentation_robotics]

To refresh a bundle that has drifted, follow datafiles/README.md, then update
dr_spec.source.json with the checkout's `git rev-parse HEAD` and spec/VERSION.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

DATAFILES = Path(__file__).resolve().parents[1] / "datafiles"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--dr-repo",
        type=Path,
        default=Path("~/workspace/documentation_robotics"),
        help="A checkout of the Documentation Robotics repository, on the spec to check against",
    )
    args = parser.parse_args()
    repo = args.dr_repo.expanduser()
    tsx = repo / "node_modules" / ".bin" / "tsx"
    if not tsx.exists():
        print(f"No {tsx}: run `npm install` in {repo}", file=sys.stderr)
        return 2

    record = json.loads((DATAFILES / "dr_spec.source.json").read_text())
    held = (repo / "spec" / "VERSION").read_text().strip()
    failed = False
    if held != record["dr_spec_version"]:
        print(f"The bundle holds DR spec {record['dr_spec_version']}; the checkout has {held}.")
        failed = True

    check = subprocess.run(
        [
            str(tsx),
            str(repo / "spec" / "tools" / "src" / "spec-to-bundle.ts"),
            "check",
            "--bundle",
            str(DATAFILES / "dr_spec.bundle.json"),
        ],
        cwd=repo,
    )
    return 1 if failed or check.returncode else 0


if __name__ == "__main__":
    sys.exit(main())
