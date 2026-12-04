#!/usr/bin/env python
"""
Propose a proposal document (`context-studio-proposal`, see
domain/versioning/proposal_document.py) as one change proposal on the taxonomy
it names, for review in Context Studio.

Nothing in the ontology changes: the operations wait as pending until someone
applies or rejects them (the taxonomy's approval policy may apply what it
allows). A document whose names don't resolve against the workspace (an
unknown identifier, a field the kind can't set) is listed and nothing is
proposed. Export the decided proposal with `export_proposal_document.py`.

Usage (from local-server/, venv active):
    python scripts/import_proposal_document.py DOCUMENT.json [--dry-run]
"""

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path
from typing import cast

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.connection import DatabaseManager
from adapters.persistence.sqlite.litmus_repo import SQLiteLitmusRepository
from adapters.persistence.sqlite.mapping_repo import SQLiteMappingRepository
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from config import get_config_manager
from domain.litmus.services import LitmusService
from domain.mapping.services import MappingService
from domain.ontology.ports import EmbeddingService, OntologyRepository
from domain.ontology.services import OntologyService
from domain.versioning.exceptions import ProposalValidationError
from domain.versioning.proposal_document import (
    ProposalDocumentError,
    check_document_header,
    import_document,
)
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import ProposalSource
from domain.versioning.revert_service import RevertService


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", type=Path, help="Path to the proposal document JSON")
    parser.add_argument("--dry-run", action="store_true", help="Validate only; store nothing")
    args = parser.parse_args()

    try:
        document = json.loads(args.document.read_text())
        check_document_header(document)
    except (OSError, ValueError) as exc:
        print(f"Cannot read document: {exc}", file=sys.stderr)
        return 1

    settings = get_config_manager().get_settings()
    db_manager = DatabaseManager()
    db_manager.initialize(
        local_db_url=f"sqlite:///{settings.database.local_db_path}",
        operations_db_url=f"sqlite:///{settings.database.operations_db_path}",
    )
    session_factory = db_manager.get_local_session_factory()
    repo = cast(OntologyRepository, SQLiteOntologyRepository(session_factory))
    mappings = SQLiteMappingRepository(session_factory)
    litmus = SQLiteLitmusRepository(session_factory)
    publisher = InProcessEventPublisher()
    # Proposing only reads the ontology; no embedding model is needed.
    service = ProposalService(
        SQLiteChangeProposalRepository(session_factory),
        OntologyService(repo, cast(EmbeddingService, None), publisher),
        repo,
        RevertService(
            SQLiteChangeRepository(session_factory),
            repo,
            mapping_repo=mappings,
            litmus_repo=litmus,
        ),
        mapping_service=MappingService(mappings, repo, publisher),
        litmus_service=LitmusService(litmus, repo, publisher),
    )

    try:
        proposal = import_document(
            document,
            service,
            repo,
            ProposalSource.PIPELINE,
            dry_run=args.dry_run,
            mappings=mappings,
        )
    except ProposalDocumentError as exc:
        print(f"Not proposed; {len(exc.problems)} problems:", file=sys.stderr)
        for problem in exc.problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1
    except ProposalValidationError as exc:
        print(f"Not proposed; {len(exc.errors)} operations are invalid:", file=sys.stderr)
        for error in exc.errors:
            seq = f"seq {error.seq}" if error.seq is not None else "proposal"
            print(f"  - {seq}: {error.code}: {error.message}", file=sys.stderr)
        return 1

    label = "Dry run (not stored)" if args.dry_run else f"Proposed {proposal.id}"
    print(f"{label}: {proposal.title}")
    counts = Counter(f"{o.op.value} {o.kind.value} ({o.scope.value})" for o in proposal.operations)
    for key, count in sorted(counts.items()):
        print(f"  {count:4d}  {key}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
