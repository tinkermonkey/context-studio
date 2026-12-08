#!/usr/bin/env python
"""
Write a change proposal as a proposal document (`context-studio-proposal`, see
domain/versioning/proposal_document.py): its operations by identifier, each
with its decision (status, reason, the reviewer's edits, what it made,
decided_at and decided_by). Works for any proposal; operations of a kind the
document doesn't carry are listed under `skipped`.

Usage (from local-server/, venv active):
    python scripts/export_proposal_document.py PROPOSAL_ID OUT.json

It reads the databases config.json names and stops, naming the upgrade
command, when local.db is behind the code. A running server answers the same
document at GET /api/proposals/{id}/document; a 404 there means the server
runs older code than this checkout, so restart it on current main.
"""

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adapters.persistence.sqlite.connection import DatabaseManager
from adapters.persistence.sqlite.mapping_repo import SQLiteMappingRepository
from adapters.persistence.sqlite.migrate import DatabaseBehindError, DatabaseKind, require_head
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from config import get_config_manager
from domain.versioning.proposal_document import ProposalDocumentError, export_document
from domain.versioning.proposal_service import latest_decisions


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proposal_id", help="The change proposal's id")
    parser.add_argument("out", type=Path, help="Where to write the document")
    args = parser.parse_args()

    settings = get_config_manager().get_settings()
    # A database behind the code fails mid-export on a missing column; say so first
    try:
        require_head(DatabaseKind.LOCAL, Path(settings.database.local_db_path))
    except DatabaseBehindError as error:
        print(f"Not exporting: {error}", file=sys.stderr)
        return 1
    db_manager = DatabaseManager()
    db_manager.initialize(
        local_db_url=f"sqlite:///{settings.database.local_db_path}",
        operations_db_url=f"sqlite:///{settings.database.operations_db_path}",
    )
    session_factory = db_manager.get_local_session_factory()
    proposals = SQLiteChangeProposalRepository(session_factory)
    proposal = proposals.get(args.proposal_id)
    if proposal is None:
        print(f"No change proposal {args.proposal_id}", file=sys.stderr)
        return 1
    recorded = latest_decisions(proposals, proposal.id)
    try:
        document = export_document(
            proposal,
            SQLiteOntologyRepository(session_factory),
            recorded,
            SQLiteMappingRepository(session_factory),
        )
    except ProposalDocumentError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    args.out.write_text(json.dumps(document, indent=2) + "\n")
    counts = Counter(o["decision"]["status"] for o in document["operations"])
    summary = ", ".join(f"{count} {status}" for status, count in sorted(counts.items()))
    skipped = f"; {len(document['skipped'])} skipped" if document["skipped"] else ""
    print(f"Wrote {len(document['operations'])} operations ({summary}{skipped}) to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
