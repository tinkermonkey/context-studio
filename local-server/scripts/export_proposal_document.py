#!/usr/bin/env python
"""
Write a change proposal as a proposal document (`context-studio-proposal`, see
domain/interchange/proposal_document.py): its operations by identifier, each
with its decision (status, reason, the reviewer's edits, what it made,
decided_at and decided_by). Works for any proposal; operations of a kind the
document doesn't carry are listed under `skipped`.

Usage (from local-server/, venv active):
    python scripts/export_proposal_document.py PROPOSAL_ID OUT.json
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
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from config import get_config_manager
from domain.versioning.gold import DecisionFilter, by_operation
from domain.versioning.proposal_document import ProposalDocumentError, export_document


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proposal_id", help="The change proposal's id")
    parser.add_argument("out", type=Path, help="Where to write the document")
    args = parser.parse_args()

    settings = get_config_manager().get_settings()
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
    recorded = by_operation(
        proposals.list_decisions(DecisionFilter(proposal_id=proposal.id, include_superseded=True))
    )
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
