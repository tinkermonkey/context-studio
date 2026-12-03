"""
Import a Context Studio claims file (`context-studio-claims`) into its taxonomy.

Reads the JSONL file (xz-compressed when the name ends in .xz), resolves the
entity names it uses, stores its claims (replacing earlier imports by key) and
records its verdicts. The format is described in
domain/interchange/claims_file.py and documentation/features/backend/
claims-file-format.md.

Usage (from local-server/, with the taxonomy already in the workspace):

    python scripts/import_claims.py PATH
"""

import argparse
import json
import lzma
import os
import sys
from pathlib import Path
from typing import Any

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adapters.persistence.sqlite.claim_repo import SQLiteClaimRepository
from adapters.persistence.sqlite.connection import DatabaseManager
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from config import get_config_manager
from domain.interchange.claims_file import (
    ClaimsFileError,
    ClaimsImport,
    import_claims_file,
    read_claims_file,
)
from domain.versioning.claims import ClaimService


def read_jsonl(path: Path) -> list[Any]:
    """
    The JSON values in a JSONL file, read through xz when the name ends in .xz.

    Raises:
        ClaimsFileError: If a line is not JSON (naming the line)
    """
    opener: Any = lzma.open if path.suffix == ".xz" else open
    values = []
    with opener(path, "rt", encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                values.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ClaimsFileError(f"Line {number}: not JSON ({exc.msg})") from exc
    return values


def report(result: ClaimsImport) -> str:
    """What the import stored, for the console."""
    lines = [
        f"Claims stored: {result.claims}",
        f"References: {result.references}, {result.unresolved_references} unresolved"
        f" ({len(result.unresolved)} distinct names matched no entity)",
        *(f"  - {name}" for name in result.unresolved),
    ]
    if result.unresolved_subjects:
        lines.append(f"Subjects that matched no entity: {', '.join(result.unresolved_subjects)}")
    lines.append(f"Verdicts recorded: {result.verdicts}")
    if result.verdicts_under_other_verdicts:
        lines.append(
            "Verdicts not recorded over someone else's: "
            + ", ".join(result.verdicts_under_other_verdicts)
        )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("path", type=Path, help="The claims file (.jsonl or .jsonl.xz)")
    args = parser.parse_args()

    settings = get_config_manager().get_settings()
    db_manager = DatabaseManager()
    db_manager.initialize(
        local_db_url=f"sqlite:///{settings.database.local_db_path}",
        operations_db_url=f"sqlite:///{settings.database.operations_db_path}",
    )
    session_factory = db_manager.get_local_session_factory()
    repo = SQLiteOntologyRepository(session_factory)
    service = ClaimService(SQLiteClaimRepository(session_factory), repo)
    try:
        result = import_claims_file(service, repo, read_claims_file(read_jsonl(args.path)))
    except (OSError, lzma.LZMAError, UnicodeDecodeError, ValueError) as exc:
        # ClaimsFileError is a ValueError, as are the claim service's refusals
        print(f"{args.path}: {exc}", file=sys.stderr)
        return 1
    print(report(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
