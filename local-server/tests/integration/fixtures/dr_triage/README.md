# DR triage snapshots

DR's split claims and triage bench gold, copied from the `documentation_robotics`
repo's `cli/scripts/spec-enrich/data/triage/` at commit `2890207e` ("enrich:
reflection stage (sorting questions) for relationship claims"), then converted. They
exist only on DR's `wf_7c26f604` worktree branch, not on DR main, so they are pinned here.

| File | What it is |
|---|---|
| `claims.context-studio-claims.jsonl.xz` | The 1,462 claims and 10 gold verdicts, in the `context-studio-claims` format (#1895; see `documentation/features/backend/claims-file-format.md`) |
| `categories.json` | DR's triage vocabulary (`cli/scripts/spec-enrich/lib/triage-types.ts` CATEGORIES), as a DR pipeline configuration lists it: the default configurations' categories are neutral, so the DR golden tests configure these |

DR's spec ids are written as the identifiers the pinned DR 0.10.0 spec gets on import
(class, relationship type, `<class>.<attribute>`), ids that map to nothing are left as
they are, and each gold row is its claim's `verdict` (`adjudicated_by` `dr-bench-gold`).
DR owns the translation: its `spec/tools/src/claims-file.ts export` writes the same format
from its live claims (#1608), and `scripts/import_claims.py` loads it.
`tests/integration/interchange/test_claims_file.py` imports this file with no DR code.
